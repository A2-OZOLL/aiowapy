import subprocess
import sys
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[2] / "examples" / "offline_demo.py"


def run_demo(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(DEMO), *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize("explicit", [False, True])
def test_offline_demo_preserves_existing_session(tmp_path: Path, explicit: bool) -> None:
    path = tmp_path / ("existing.session" if explicit else "demo.session")
    sentinel = b"keep this file unchanged"
    path.write_bytes(sentinel)

    result = run_demo(tmp_path, str(path)) if explicit else run_demo(tmp_path)

    assert path.read_bytes() == sentinel
    assert result.returncode != 0
    assert path.name in result.stderr
    assert "already exists" in result.stderr
    assert "new path" in result.stderr


def test_offline_demo_accepts_fresh_gif_session_path(tmp_path: Path) -> None:
    path = tmp_path / "demo.session"
    result = run_demo(tmp_path, str(path))

    assert result.returncode == 0, result.stderr
    assert path.stat().st_size > 0
    assert "messages stored in demo.session" in result.stdout
