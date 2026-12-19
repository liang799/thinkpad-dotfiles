"""Local helpers shared with the rest of the desktop."""

import subprocess
from pathlib import Path

BIN = Path.home() / ".local/bin"
PANEL = str(BIN / "genome-panel")
LAPTOP = str(BIN / "laptop-control")


def output(*args):
    """Read a status command from a worker thread. Missing services are normal."""
    try:
        return subprocess.check_output(
            args, text=True, timeout=2, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def notify(*args):
    try:
        subprocess.run(["notify-send", *args], timeout=3, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass
