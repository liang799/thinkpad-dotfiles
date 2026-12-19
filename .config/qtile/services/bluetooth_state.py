"""Bluetooth menu state. Transitions are independent of Qtile, D-Bus and the clock."""

from dataclasses import dataclass, replace
from enum import Enum, auto

PAGE = 5


class Adapter(Enum):
    LOADING = auto()
    UNAVAILABLE = auto()
    MISSING = auto()
    OFF = auto()
    IDLE = auto()
    SCANNING = auto()
    RESULTS = auto()


@dataclass(frozen=True)
class Device:
    path: str
    name: str
    icon: str
    paired: bool
    connected: bool
    battery: int | None


@dataclass(frozen=True)
class Snapshot:
    adapter: Adapter = Adapter.LOADING
    devices: tuple[Device, ...] = ()
    remaining: int = 0

    @property
    def powered(self):
        if self.adapter in (Adapter.LOADING, Adapter.UNAVAILABLE, Adapter.MISSING):
            return None
        return self.adapter != Adapter.OFF

    @property
    def connected(self):
        return sum(d.connected for d in self.devices)

    def find(self, path):
        return next((d for d in self.devices if d.path == path), None)


class Action(Enum):
    TURN_ON = auto()
    TURN_OFF = auto()
    SEARCH = auto()
    STOP = auto()
    DECLINE = auto()
    CONFIRM = auto()


class Question(Enum):
    PIN = auto()
    PASSKEY = auto()
    DISPLAY = auto()
    MATCH = auto()
    PAIR = auto()
    SERVICE = auto()


@dataclass(frozen=True)
class Browsing:
    notice: str = ""
    expires: float = 0
    error: bool = False


@dataclass(frozen=True)
class Running:
    command: Action | Device


@dataclass(frozen=True)
class Asking:
    device: Device
    question: Question
    code: str = ""

    @property
    def editing(self):
        return self.question in (Question.PIN, Question.PASSKEY)

    def edit(self, key):
        if key == "\b":
            return replace(self, code=self.code[:-1])
        if self.question == Question.PIN and key.isalnum():
            return replace(self, code=(self.code + key)[:16])
        if self.question == Question.PASSKEY and key.isdigit():
            return replace(self, code=(self.code + key)[:6])
        return self


@dataclass(frozen=True)
class MenuState:
    """Browsing → Running ⇄ Asking. Completion returns to Browsing with feedback."""

    snapshot: Snapshot = Snapshot()
    flow: Browsing | Running | Asking = Browsing()
    offset: int = 0

    @property
    def target(self):
        match self.flow:
            case Running(Device() as device) | Asking(device):
                return device
        return None

    @property
    def power_action(self):
        if self.snapshot.powered is None:
            return None
        return Action.TURN_OFF if self.snapshot.powered else Action.TURN_ON

    @property
    def changing_power(self):
        return isinstance(self.flow, Running) and self.flow.command in (
            Action.TURN_ON, Action.TURN_OFF,
        )

    @property
    def show_devices(self):
        return self.snapshot.powered is True and not self.changing_power and not isinstance(self.flow, Asking)

    @property
    def scan_action(self):
        if not self.show_devices or self.target:
            return None
        return Action.STOP if self.snapshot.adapter == Adapter.SCANNING else Action.SEARCH

    @property
    def needs_answer(self):
        return isinstance(self.flow, Asking) and self.flow.question != Question.DISPLAY

    def allows(self, action):
        if action is None:
            return False
        if isinstance(self.flow, Browsing):
            if isinstance(action, Device):
                return self.show_devices and action in self.snapshot.devices
            return action in (self.power_action, self.scan_action)
        if self.needs_answer:
            return action == Action.DECLINE or (
                action == Action.CONFIRM and (not self.flow.editing or bool(self.flow.code))
            )
        return False

    def start(self, command):
        if not isinstance(self.flow, Browsing) or not self.allows(command):
            return self
        return replace(self, flow=Running(command))

    def prompt(self, question, code=""):
        """A BlueZ request suspends the device operation until answered or canceled."""
        if not self.target:
            return self
        if question is None:
            return replace(self, flow=Running(self.target))
        return replace(self, flow=Asking(self.target, question, code))

    def paired(self):
        if not self.target:
            return self
        return replace(self, flow=Running(replace(self.target, paired=True)))

    def edit(self, key):
        if isinstance(self.flow, Asking) and self.flow.editing:
            return replace(self, flow=self.flow.edit(key))
        return self

    def scroll(self, step):
        if not isinstance(self.flow, Browsing):
            return self
        end = max(0, len(self.snapshot.devices) - PAGE)
        return replace(self, offset=max(0, min(self.offset + step, end)))

    def polled(self, snapshot, now):
        # A poll started before a click cannot complete the queued command.
        if not isinstance(self.flow, Browsing):
            return self
        if snapshot.adapter != self.snapshot.adapter and not snapshot.powered:
            return MenuState(snapshot)
        feedback = self.flow if self.flow.expires > now else Browsing()
        return MenuState(snapshot, feedback, self.offset).scroll(0)

    def finished(self, snapshot, now, error=""):
        if isinstance(self.flow, Browsing):
            return self
        if snapshot.adapter == Adapter.UNAVAILABLE:
            return MenuState(snapshot)
        if error:
            feedback = Browsing(error, now + 7, error=True)
            return MenuState(snapshot, feedback, self.offset).scroll(0)

        device = self.target
        if device and snapshot.powered:
            result = snapshot.find(device.path)
            connected = result is not None and result.connected
            if connected != device.connected:
                verb = "Connected to" if connected else "Disconnected from"
                return MenuState(snapshot, Browsing(f"{verb} {device.name}", now + 5))
        return MenuState(snapshot)
