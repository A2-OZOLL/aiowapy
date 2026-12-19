"""Guarantees from spec section 5: commit before return, atomicity, single writer."""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

import pytest

from aiowapy.store import SessionStore

ALICE = "491111111111.0:0@s.whatsapp.net"
BOB = "492222222222.0:0@s.whatsapp.net"


async def test_put_session_is_committed_before_return(tmp_path: Path) -> None:
    """Write-ahead rule: once the call returns, another connection sees the write."""
    path = tmp_path / "bot.session"
    store = SessionStore(path)
    await store.open()
    try:
        await store.put_session(ALICE, b"ratchet-state")
        with sqlite3.connect(path) as raw:
            row = raw.execute("SELECT record FROM sessions WHERE jid = ?", (ALICE,)).fetchone()
        assert row is not None
        assert bytes(row[0]) == b"ratchet-state"
    finally:
        await store.close()


async def test_failed_transaction_rolls_back_all_statements(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            async with store._tx(write=True) as conn:
                await conn.execute("INSERT INTO meta (key, value) VALUES ('probe', '1')")
                await conn.execute("INSERT INTO meta (key, value) VALUES ('probe', '2')")
        assert await store.get_meta("probe") is None
    finally:
        await store.close()


async def test_concurrent_writes_do_not_fail_or_lose_data(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    try:
        await asyncio.gather(
            *(
                store.put_session(f"49111111{i:04d}@s.whatsapp.net", f"rec-{i}".encode())
                for i in range(50)
            )
        )
        for i in range(50):
            jid = f"49111111{i:04d}@s.whatsapp.net"
            assert await store.get_session(jid) == f"rec-{i}".encode()
    finally:
        await store.close()


async def test_consume_prekey_is_atomic_under_concurrency(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    try:
        await store.add_prekeys([(1, b"only-one")])
        results = await asyncio.gather(*(store.consume_prekey(1) for _ in range(10)))
        assert [r for r in results if r is not None] == [b"only-one"]
    finally:
        await store.close()


async def test_second_client_can_open_same_file(tmp_path: Path) -> None:
    """WAL lets another connection open the same file and read the data."""
    path = tmp_path / "bot.session"
    first = SessionStore(path)
    await first.open()
    try:
        await first.put_session(ALICE, b"state")
        second = SessionStore(path)
        await second.open()
        try:
            assert await second.get_session(ALICE) == b"state"
        finally:
            await second.close()
    finally:
        await first.close()


async def test_close_is_idempotent(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    await store.close()
    await store.close()


async def test_delete_sessions_for_user_includes_primary_device(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    try:
        await store.put_session("491111111111@s.whatsapp.net", b"primary")
        await store.put_session("491111111111:2@s.whatsapp.net", b"device")
        await store.put_session("491111111111:2@c.us", b"other-domain")
        await store.delete_sessions_for_user("491111111111")
        assert await store.get_session("491111111111@s.whatsapp.net") is None
        assert await store.get_session("491111111111:2@s.whatsapp.net") is None
        assert await store.get_session("491111111111:2@c.us") == b"other-domain"
    finally:
        await store.close()


async def test_session_lock_blocks_same_device_but_not_others(tmp_path: Path) -> None:
    """The keyed lock serializes one device while an unrelated device gets in."""
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    alice_held = asyncio.Event()
    alice_queued = asyncio.Event()
    alice_second = asyncio.Event()
    bob_entered = asyncio.Event()
    release = asyncio.Event()

    async def hold_alice() -> None:
        async with store.session_lock(ALICE):
            alice_held.set()
            await release.wait()

    async def use_alice_again() -> None:
        alice_queued.set()
        async with store.session_lock(ALICE):
            alice_second.set()

    async def use_bob() -> None:
        async with store.session_lock(BOB):
            bob_entered.set()

    tasks: list[asyncio.Task[None]] = [asyncio.create_task(hold_alice())]
    try:
        await asyncio.wait_for(alice_held.wait(), 1)
        tasks.append(asyncio.create_task(use_alice_again()))
        await asyncio.wait_for(alice_queued.wait(), 1)
        tasks.append(asyncio.create_task(use_bob()))
        await asyncio.wait_for(bob_entered.wait(), 1)
        assert not alice_second.is_set()
        release.set()
        await asyncio.wait_for(alice_second.wait(), 1)
    finally:
        release.set()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await store.close()


async def test_cancelled_waiter_does_not_block_later_holder(tmp_path: Path) -> None:
    """Cancelling a queued device operation must not wedge the lock for later callers."""
    store = SessionStore(tmp_path / "bot.session")
    await store.open()
    alice_held = asyncio.Event()
    waiter_queued = asyncio.Event()
    waiter_entered = asyncio.Event()
    later_queued = asyncio.Event()
    later_entered = asyncio.Event()
    release = asyncio.Event()

    async def hold_alice() -> None:
        async with store.session_lock(ALICE):
            alice_held.set()
            await release.wait()

    async def cancelled_waiter() -> None:
        waiter_queued.set()
        async with store.session_lock(ALICE):
            waiter_entered.set()

    async def later_alice() -> None:
        later_queued.set()
        async with store.session_lock(ALICE):
            later_entered.set()

    tasks: list[asyncio.Task[None]] = [asyncio.create_task(hold_alice())]
    try:
        await asyncio.wait_for(alice_held.wait(), 1)
        waiting = asyncio.create_task(cancelled_waiter())
        tasks.append(waiting)
        await asyncio.wait_for(waiter_queued.wait(), 1)
        waiting.cancel()
        await asyncio.gather(waiting, return_exceptions=True)
        assert waiting.cancelled()
        assert not waiter_entered.is_set()

        tasks.append(asyncio.create_task(later_alice()))
        await asyncio.wait_for(later_queued.wait(), 1)
        release.set()
        await asyncio.wait_for(later_entered.wait(), 1)
    finally:
        release.set()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await store.close()
