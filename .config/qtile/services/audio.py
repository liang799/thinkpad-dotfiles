"""One default output for the volume keys, bar, slider and on-screen display."""

import asyncio
import os
from dataclasses import dataclass, replace

from services.commands import output

SINK = "@DEFAULT_AUDIO_SINK@"
MIC_MUTE = "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"
STEP = 5


@dataclass(frozen=True)
class Output:
    level: int | None = None
    muted: bool = False
    device: str = "Default output"


def read_output(device):
    value = output("wpctl", "get-volume", SINK)
    try:
        level = round(float(value.split()[1]) * 100)
    except (ValueError, IndexError, OverflowError):
        return Output()

    if not device:
        lines = output("wpctl", "inspect", SINK).splitlines()
        device = next(
            (line.partition("=")[2].strip(' "') for line in lines if "node.description =" in line),
            "Default output",
        )
    return Output(level, "MUTED" in value, device)


def write_output(changes):
    if "level" in changes:
        output("wpctl", "set-volume", "-l", "1.0", SINK, f"{changes['level']}%")
    if "muted" in changes:
        output("wpctl", "set-mute", SINK, str(int(changes["muted"])))


class VolumeController:
    """Show input immediately. Only one worker ever talks to wpctl."""

    def __init__(self, on_change):
        self.on_change = on_change
        self.state = Output()
        self.pending = {}
        self.wake = asyncio.Event()
        self.inspect = False
        self.subscribed = False
        self.tasks = []

    def start(self):
        self.tasks = [asyncio.create_task(self.run()), asyncio.create_task(self.listen())]

    def stop(self):
        for task in self.tasks:
            task.cancel()
        self.tasks.clear()

    def refresh(self, *, device=False):
        self.inspect |= device
        self.wake.set()

    def publish(self, state):
        if state != self.state:
            self.state = state
            self.on_change(state)

    def change(self, **changes):
        if self.state.level is None:
            self.refresh()
            return
        target = replace(self.state, **changes)
        if target != self.state:
            # A drag or a key repeat replaces any unsent target for that field.
            self.pending.update(changes)
            self.publish(target)
            self.wake.set()

    def set_level(self, level):
        self.change(level=max(0, min(100, round(level))))

    def adjust(self, step):
        self.set_level((self.state.level or 0) + step)

    def toggle_mute(self):
        self.change(muted=not self.state.muted)

    async def wait(self, seconds):
        try:
            await asyncio.wait_for(self.wake.wait(), seconds)
        except TimeoutError:
            pass

    async def run(self):
        while True:
            self.wake.clear()
            if self.pending:
                changes, self.pending = self.pending, {}
                await asyncio.to_thread(write_output, changes)
                # Bound the write rate and give repeats priority over readback.
                await asyncio.sleep(0.016)
                if not self.pending:
                    self.wake.clear()
                    await self.wait(0.08)
                continue

            device = None if self.inspect else self.state.device
            self.inspect = False
            state = await asyncio.to_thread(read_output, device)
            if self.pending:
                # This read started before the most recent user input.
                self.inspect |= device is None
                continue
            self.publish(state)
            await self.wait(20 if self.subscribed and state.level is not None else 2)

    async def listen(self):
        """React to mixer and output changes. Poll if pipewire-pulse is offline."""
        while True:
            proc = None
            try:
                proc = await asyncio.create_subprocess_exec(
                    "pactl", "subscribe", stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"},
                )
                self.subscribed = True
                async for line in proc.stdout:
                    if b" on server " in line or b" on card " in line:
                        self.refresh(device=True)
                    elif b" on sink " in line:
                        self.refresh(device=b"'change'" not in line)
            except OSError:
                pass
            finally:
                self.subscribed = False
                if proc is not None:
                    if proc.returncode is None:
                        try:
                            proc.terminate()
                        except ProcessLookupError:
                            pass
                    await proc.wait()
            self.refresh()
            await asyncio.sleep(5)
