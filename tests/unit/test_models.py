from __future__ import annotations

import pytest

from aiowapy.models import KIND_GROUP, KIND_USER, Peer


@pytest.mark.parametrize(
    ("peer", "expected_name", "expected_is_group"),
    [
        # Competing names: contact wins over push name and subject.
        (
            Peer(
                jid="123@s.whatsapp.net",
                kind=KIND_USER,
                contact_name="Contact",
                push_name="Push",
                subject="Subject",
            ),
            "Contact",
            False,
        ),
        # Push name wins over subject when contact is missing.
        (
            Peer(
                jid="123@s.whatsapp.net",
                kind=KIND_USER,
                push_name="Push",
                subject="Subject",
            ),
            "Push",
            False,
        ),
        # Subject is used when contact and push name are missing.
        (
            Peer(jid="123@s.whatsapp.net", kind=KIND_USER, subject="Subject"),
            "Subject",
            False,
        ),
        # Group with only a subject.
        (
            Peer(jid="123@g.us", kind=KIND_GROUP, subject="Group subject"),
            "Group subject",
            True,
        ),
        # JID-only user.
        (Peer(jid="123@s.whatsapp.net", kind=KIND_USER), "123@s.whatsapp.net", False),
        # JID-only group.
        (Peer(jid="123@g.us", kind=KIND_GROUP), "123@g.us", True),
        # Empty strings fall through to the next value.
        (
            Peer(
                jid="123@s.whatsapp.net",
                kind=KIND_USER,
                contact_name="",
                push_name="Push",
            ),
            "Push",
            False,
        ),
        (
            Peer(
                jid="123@g.us",
                kind=KIND_GROUP,
                contact_name="",
                push_name="",
                subject="Group subject",
            ),
            "Group subject",
            True,
        ),
        # Everything missing or empty falls back to the JID.
        (
            Peer(
                jid="123@g.us",
                kind=KIND_GROUP,
                contact_name="",
                push_name=None,
                subject="",
            ),
            "123@g.us",
            True,
        ),
        (
            Peer(
                jid="123@s.whatsapp.net",
                kind=KIND_USER,
                contact_name=None,
                push_name="",
                subject=None,
            ),
            "123@s.whatsapp.net",
            False,
        ),
    ],
)
def test_peer_display_name_fallback(
    peer: Peer, expected_name: str, expected_is_group: bool
) -> None:
    assert peer.name == expected_name
    assert peer.is_group is expected_is_group
