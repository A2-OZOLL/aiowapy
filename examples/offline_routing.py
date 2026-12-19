import asyncio

from aiowapy import F, MessageEvent, Router


async def main() -> None:
    router = Router()

    @router.message(F.text.equals("ping"))
    async def on_ping(event: MessageEvent) -> None:
        print(f"on_ping: {event.text}")

    event1 = MessageEvent(
        chat_jid="demo@example.invalid",
        sender_jid="demo@example.invalid",
        message_id="offline-1",
        text="ping",
    )
    event2 = MessageEvent(
        chat_jid="demo@example.invalid",
        sender_jid="demo@example.invalid",
        message_id="offline-2",
        text="hello",
    )

    called = await router.dispatch(event1)
    print(f"{event1.text!r}: {called} handler(s)")

    called = await router.dispatch(event2)
    print(f"{event2.text!r}: {called} handler(s)")


if __name__ == "__main__":
    asyncio.run(main())
