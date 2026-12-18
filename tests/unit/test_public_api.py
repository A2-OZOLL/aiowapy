from __future__ import annotations

import aiowapy
import aiowapy.events

EVENT_NAMES = (
    "ChatStateEvent",
    "ConnectedEvent",
    "DisconnectedEvent",
    "EditEvent",
    "HistorySyncEvent",
    "MessageEvent",
    "NotificationEvent",
    "PresenceEvent",
    "ReceiptEvent",
    "ReactionEvent",
    "RevokeEvent",
)


def test_event_exports_are_the_events_module_objects() -> None:
    for name in EVENT_NAMES:
        exported = getattr(aiowapy, name)
        source = getattr(aiowapy.events, name)
        assert exported is source
        assert aiowapy.__all__.count(name) == 1


def test_all_exports_resolve_to_package_attributes() -> None:
    for name in aiowapy.__all__:
        assert getattr(aiowapy, name) is not None
