# Storage and history

`*.session` is a single SQLite file that holds the whole state of the account, in the
spirit of Pyrogram: credentials, Signal sessions, prekeys, app state, **chats, contacts,
messages and reactions**.

## Chats and contacts

```python
chats = await client.get_chats()          # newest conversation first
users = await client.get_users()          # contacts the bot has seen
groups = await client.get_groups()

chat = await client.get_chat(jid)
print(chat.name)          # contact name -> push name -> subject -> jid
print(chat.kind)          # "user" or "group"
print(chat.last_message_at, chat.total_messages)
```

Names are refined, never wiped: a `None` from a later stanza does not erase what is
already stored. A push name comes from the `notify` attribute of incoming messages and
from history sync; a contact name is yours:

```python
await client.set_contact_name(jid, "Mom")
await client.save_contact(jid, "Mom", phone="49123456789")
```

## Message history

```python
history = await client.get_chat_history(chat_jid, limit=50)
for message in history:                   # newest first
    print(message.timestamp, message.sender_jid, message.text, message.outgoing)

if history:
    last = history[-1]
    older = await client.get_chat_history(
        chat_jid,
        limit=50,
        before_timestamp=last.timestamp,
        before_message_id=last.message_id,
    )

one = await client.get_message(chat_jid, message_id)
```

A stored message holds only the **attachment metadata** (`url`, `direct_path`, `media_key`,
hashes and size) in `*.session` — never the decrypted file bytes. Calling
`download_stored` still needs an active client connection and fetches the encrypted blob
from the remote media host, so expired or unavailable blobs can fail.

When handling stored attachments, guard for missing rows, text-only messages (`message.media is None`),
and failed remote downloads:

```python
from aiowapy import ClientError, WapyError

message = await client.get_message(chat_jid, message_id)
if message is None:
    print("message not found in local session")
elif message.media is None:
    print("message is text-only (no attachment)")
else:
    try:
        data = await client.download_stored(message)
    except (ClientError, WapyError) as exc:
        print(f"could not fetch stored attachment for {message.message_id}: {exc}")
    else:
        # Persist `data` yourself if you need long-term offline access
        ...
```

If you need guaranteed long-term offline access to files, save the decrypted `data` bytes
to your own object store or disk right after receiving the attachment instead of relying
on re-downloading later (see [Media](media.md)). Avoid logging sensitive fields from
`message.media` such as `media_key`, `url`, `direct_path`, or file hashes.

You can write rows yourself — useful for importing an export or seeding a bot:

```python
await client.save_message(chat_jid, message_id, "hello", sender_jid=jid, timestamp=now)
```

## Reactions

```python
pairs = await client.reactions(chat_jid, message_id)   # [(sender_jid, emoji), ...]
```

## Address mappings (PN and LID)

WhatsApp accounts can have both a phone-number JID (`...@s.whatsapp.net`) and a linked
identifier (`...@lid`). When your phone sends address mappings (for example during
history sync), they are stored in `lid_mappings` and can be queried locally in either
direction:

```python
lid = await client.lid_for("49123456789@s.whatsapp.net")
if lid is None:
    print("no LID recorded yet for this phone number")

pn = await client.pn_for("100000000000001@lid")
if pn is not None:
    print("phone JID:", pn)
```

Both `Client.lid_for` and `Client.pn_for` perform a **local SQLite lookup** in the
`.session` file — they never send a network request to WhatsApp, so either call returns
`None` until the phone supplies that mapping.

Note that LID-based encryption is **not** implemented yet: Signal sessions still run
against phone-number device JIDs (see
[Protocol and limitations](protocol.md#not-implemented)).

## History sync

WhatsApp sends history to a new device in encrypted chunks announced by a protocol
message. The library downloads, decrypts and unpacks them, writes peers and messages to
the session file, and emits `HistorySyncEvent`:

```python
@client.router.on(HistorySyncEvent)
async def on_chunk(event: HistorySyncEvent) -> None:
    print(f"{event.chats} chats, {event.messages} messages, more={event.has_more}")
```

The chunk format:

| Step | Detail |
|---|---|
| Announcement | `ProtocolMessage` type 5 with `HistorySyncNotification` |
| Payload | encrypted blob on a media host, media type `md-msg-hist` |
| Encoding | AES-CBC + HMAC, then gzip, then protobuf `HistorySync` |
| Content | conversations, messages, push names, phone→LID mappings |

Duplicates are filtered: a message id is stored once, no matter how many chunks mention
it.

## Tables

| Table | Contents |
|---|---|
| `creds` | device credentials (private keys, base64) |
| `prekeys` | one-time prekeys and their upload state |
| `sessions` | Signal session records per device JID |
| `sender_keys` | sender key chains per `(group, member)` |
| `peers` | users and groups with names |
| `messages` | messages, `outgoing` flag, media JSON |
| `reactions` | one row per `(chat, message, sender)` |
| `deleted_messages` | revoked message ids |
| `lid_mappings` | phone-number JID → LID JID |
| `app_state_*` | sync keys, collection versions and the local copy |
| `groups` | cached group metadata |

Migrations are numbered files in `wapy/store/migrations/`; the schema version lives in
`meta`.
