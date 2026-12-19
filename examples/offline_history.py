"""Browse a synthetic WhatsApp-style message history without a real account.

    uv run python examples/offline_history.py

This example creates a disposable SQLite session file inside a temporary
directory, seeds it with two fictional peers and a handful of messages with
fixed timestamps, then lists the chats, reads the newest messages, and walks
one older page with the store's keyset cursor. It never opens a real session
file, reads no CLI arguments or environment variables, and removes the
temporary directory on exit.

Expected output:

    Chats:
      Bob (10000000002@s.whatsapp.net): 3 messages, last at 1700000010
      Alice (10000000001@s.whatsapp.net): 4 messages, last at 1700000004

    Newest messages with Alice:
      [1700000004] M-A4 10000000001@s.whatsapp.net: Meet at the library at five.
      [1700000003] M-A3 me: I'll bring the notes.

    Next older page with Alice:
      [1700000002] M-A2 10000000001@s.whatsapp.net: Did you finish chapter three?
      [1700000001] M-A1 10000000001@s.whatsapp.net: Yes, and the exercises too.
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import Any

from aiowapy.store import SessionStore

ALICE = "10000000001@s.whatsapp.net"
BOB = "10000000002@s.whatsapp.net"

# (chat_jid, message_id, sender_jid, timestamp, text, outgoing)
MESSAGES: tuple[tuple[str, str, str | None, int, str, bool], ...] = (
    (ALICE, "M-A1", ALICE, 1700000001, "Yes, and the exercises too.", False),
    (ALICE, "M-A2", ALICE, 1700000002, "Did you finish chapter three?", False),
    (ALICE, "M-A3", None, 1700000003, "I'll bring the notes.", True),
    (ALICE, "M-A4", ALICE, 1700000004, "Meet at the library at five.", False),
    (BOB, "M-B1", BOB, 1700000005, "Ready for the weekend?", False),
    (BOB, "M-B2", None, 1700000008, "Almost, one more chapter.", True),
    (BOB, "M-B3", BOB, 1700000010, "See you Saturday.", False),
)


async def seed(store: SessionStore) -> None:
    await store.upsert_peer(ALICE, "user", push_name="Alice")
    await store.upsert_peer(BOB, "user", push_name="Bob")
    for chat_jid, message_id, sender_jid, timestamp, text, outgoing in MESSAGES:
        await store.save_message(
            chat_jid,
            message_id,
            sender_jid=sender_jid,
            timestamp=timestamp,
            text=text,
            outgoing=outgoing,
        )


def format_message(message: dict[str, Any]) -> str:
    author = "me" if message["outgoing"] else message["sender_jid"]
    return f"  [{message['timestamp']}] {message['message_id']} {author}: {message['text']}"


async def main() -> int:
    with tempfile.TemporaryDirectory(prefix="aiowapy-offline-history-") as tmpdir:
        store = SessionStore(Path(tmpdir) / "history.session")
        await store.open()
        try:
            await seed(store)

            print("Chats:")
            for chat in await store.list_chats():
                print(
                    f"  {chat['push_name']} ({chat['jid']}): {chat['total']} messages, "
                    f"last at {chat['last_message_at']}"
                )

            first_page = await store.get_messages(ALICE, limit=2)
            print("\nNewest messages with Alice:")
            for message in first_page:
                print(format_message(message))

            cursor = first_page[-1]
            older_page = await store.get_messages(
                ALICE,
                limit=2,
                before_timestamp=cursor["timestamp"],
                before_message_id=cursor["message_id"],
            )
            print("\nNext older page with Alice:")
            for message in older_page:
                print(format_message(message))
        finally:
            await store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
