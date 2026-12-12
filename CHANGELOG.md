# Changelog

All notable changes to this project. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow
[Semantic Versioning](https://semver.org/).

## [0.2.0] — 2026-12-12

Pairing, session persistence and stanza routing now follow the reference client
much more closely; the transport gained an optional Chrome TLS fingerprint and a
frame log for protocol work.

### Added

- `WAPY_FRAME_LOG`: optional frame log for tracing protocol traffic.
- `aiowapy[fingerprint]` extra: run the WebSocket upgrade with Chrome's TLS
  fingerprint through `curl_cffi` (`WhatsAppTransport(impersonate=...)`).
- `auth_retries` and `restart_delay` on `Client` and `ClientSession`: a freshly
  linked device is retried before the session is declared dead.
- `examples/offline_demo.py` — a scripted server that drives the production
  Signal, stanza and store code; animated demo in the README and the docs.
- `CONTRIBUTING.md` with the development and review workflow.

### Changed

- `WhatsAppTransport` reads the proxy from the environment by default; pass
  `proxy=False` to connect directly, as before.
- `WhatsAppTransport.handshake()` now takes the stored Noise key and signs the
  handshake with it.
- Code pairing registers under the digit-only JID, so the phone's confirmation
  reaches this device.
- After a successful login the device is marked active and the published key
  bundle is digested, re-uploading the prekeys when the server disagrees.
- Outgoing encrypted payloads are wrapped in `<to jid=...>` like the current
  client; parsing accepts both the new and the legacy inline shape.
- Group `participant_hash` encodes the first six characters of the full SHA-256
  digest.
- Media download URLs support history and app-state messages and direct paths
  that already carry a query string.
- The registration and login payloads share `DEFAULT_APP_VERSION`.

### Fixed

- Signal session updates are authenticated and serialized, so concurrent ratchet
  steps no longer clobber each other.
- Retry receipts are validated and routed: group payloads are re-sent through the
  sender-key path, receipts from an unexpected chat are ignored.
- The store drops a primary session together with its device sessions.
- Coalesced WebSocket messages keep every frame instead of only the last one.
- Acknowledgements received before `wait_for_ack()` are retained.
- Pairing persists the account as soon as `pair-success` arrives, tolerates
  accounts that confirm without the wrapped key, and waits before restarting
  after a stream error.

## [0.1.0] — 2026-11-01

First public release. The protocol is implemented natively; live traffic is not yet
validated against production WhatsApp.

### Added

- Noise XX handshake, WABinary codec, WebSocket transport, keepalive and reconnect.
- QR pairing and phone-number pairing, prekey publication.
- Signal: X3DH, double ratchet, session serialization, prekey and one-time prekey
  sessions.
- Sending: text, replies, reactions, edits, revokes; images, video, audio, voice notes,
  documents, stickers.
- Receiving: pairwise and sender-key decryption, automatic delivery receipts, retry
  receipts in both directions.
- Groups: info, create, participants, leave, sender keys with out-of-order handling.
- Media: encrypted upload and download with hash verification.
- App state: patch sync, MAC verification, LTHash, mute/pin/mark-read/push-name.
- History sync: encrypted chunk download, unpacking, storage.
- Storage in one `.session` file: chats, contacts, messages, reactions, LID mappings.
- Filter router with `F` helpers, events, reconnect lifecycle.
