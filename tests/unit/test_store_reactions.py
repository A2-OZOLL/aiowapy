from __future__ import annotations

from pathlib import Path

from aiowapy.store import SessionStore

CHAT = "120363000000000001@g.us"
MESSAGE_ID = "message-1"
ALICE = "491111111111@s.whatsapp.net"
BOB = "492222222222@s.whatsapp.net"


async def test_reaction_replacement_and_removal_are_sender_scoped(tmp_path: Path) -> None:
    async with SessionStore(tmp_path / "bot.session") as store:
        await store.set_reaction(CHAT, MESSAGE_ID, ALICE, "👍", timestamp=1)
        await store.set_reaction(CHAT, MESSAGE_ID, BOB, "🎉", timestamp=2)
        await store.set_reaction(CHAT, MESSAGE_ID, ALICE, "❤️", timestamp=3)

        updated = await store.list_reactions(CHAT, MESSAGE_ID)
        assert len(updated) == 2
        assert {row["sender_jid"]: row["text"] for row in updated} == {
            ALICE: "❤️",
            BOB: "🎉",
        }

        await store.set_reaction(CHAT, MESSAGE_ID, ALICE, "", timestamp=4)
        removed = await store.list_reactions(CHAT, MESSAGE_ID)
        assert len(removed) == 1
        assert {row["sender_jid"]: row["text"] for row in removed} == {BOB: "🎉"}

        await store.set_reaction(CHAT, MESSAGE_ID, ALICE, "", timestamp=5)
        after_repeated_removal = await store.list_reactions(CHAT, MESSAGE_ID)
        assert len(after_repeated_removal) == 1
        assert {row["sender_jid"]: row["text"] for row in after_repeated_removal} == {BOB: "🎉"}
