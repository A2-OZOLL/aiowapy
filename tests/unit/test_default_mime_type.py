from __future__ import annotations

import pytest

from aiowapy.client import default_mime_type
from aiowapy.protocol.media import (
    MEDIA_AUDIO,
    MEDIA_DOCUMENT,
    MEDIA_IMAGE,
    MEDIA_PTT,
    MEDIA_STICKER,
    MEDIA_VIDEO,
)


@pytest.mark.parametrize(
    ("media_type", "expected"),
    [
        (MEDIA_IMAGE, "image/jpeg"),
        (MEDIA_VIDEO, "video/mp4"),
        (MEDIA_AUDIO, "audio/ogg"),
        (MEDIA_PTT, "audio/ogg; codecs=opus"),
        (MEDIA_DOCUMENT, "application/octet-stream"),
        (MEDIA_STICKER, "image/webp"),
        ("sticker", "image/webp"),
        ("unknown-media", "application/octet-stream"),
        ("", "application/octet-stream"),
    ],
)
def test_default_mime_type(media_type: str, expected: str) -> None:
    assert default_mime_type(media_type) == expected
