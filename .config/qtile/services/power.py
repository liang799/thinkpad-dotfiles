"""Session commands. The menu handles confirmation and Qtile handles logout."""

import os
import subprocess

from services.commands import notify

LOCK = ["loginctl", "lock-session", *os.getenv("XDG_SESSION_ID", "").split()]
COMMANDS = {
    "lock": LOCK,
    "sleep": ["systemctl", "--no-block", "suspend"],
    "reboot": ["systemctl", "--no-block", "reboot"],
    "poweroff": ["systemctl", "--no-block", "poweroff"],
}


def run(action):
    try:
        result = subprocess.run(COMMANDS[action], capture_output=True, timeout=12, text=True)
        if result.returncode == 0:
            return
        message = result.stderr.strip() or "The system declined this request."
    except (OSError, subprocess.TimeoutExpired) as error:
        message = str(error)
    notify(f"Could not complete {action}", message[:240])
