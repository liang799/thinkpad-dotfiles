"""Wi-Fi popup transitions. A password prompt belongs to one access point."""

from dataclasses import dataclass, field, replace
from enum import Enum, auto

PAGE = 5


class Adapter(Enum):
    LOADING = auto()
    UNAVAILABLE = auto()
    MISSING = auto()
    BLOCKED = auto()
    OFF = auto()
    ON = auto()


class Action(Enum):
    TURN_ON = auto()
    TURN_OFF = auto()
    SCAN = auto()
    JOIN = auto()
    CANCEL = auto()


class Security(Enum):
    OPEN = "Open"
    OWE = "Enhanced open"
    PSK = "WPA / WPA2"
    SAE = "WPA3"
    ENTERPRISE = "Enterprise"
    OTHER = "Secured"


@dataclass(frozen=True)
class Network:
    path: str
    name: str
    strength: int
    security: Security
    profile: str = ""
    active: str = ""

    @property
    def connected(self):
        return bool(self.active)

    @property
    def needs_setup(self):
        return not (self.active or self.profile) and self.security in (
            Security.ENTERPRISE, Security.OTHER,
        )


@dataclass(frozen=True)
class Snapshot:
    adapter: Adapter = Adapter.LOADING
    device: str = ""
    interface: str = ""
    address: str = ""
    networks: tuple[Network, ...] = ()

    @property
    def powered(self):
        if self.adapter in (Adapter.ON, Adapter.OFF):
            return self.adapter == Adapter.ON
        return None

    @property
    def current(self):
        return next((n for n in self.networks if n.connected), None)


@dataclass(frozen=True)
class Browsing:
    notice: str = ""
    expires: float = 0


@dataclass(frozen=True)
class Password:
    network: Network
    value: str = field(default="", repr=False)

    @property
    def valid(self):
        length = len(self.value)
        if self.network.security == Security.SAE:
            return 1 <= length <= 63
        return 8 <= length <= 63 or (
            length == 64 and all(c in "0123456789abcdefABCDEF" for c in self.value)
        )


@dataclass(frozen=True)
class Running:
    command: Action | Network
    password: str = field(default="", repr=False)


@dataclass(frozen=True)
class MenuState:
    snapshot: Snapshot = Snapshot()
    flow: Browsing | Password | Running = Browsing()
    offset: int = 0

    @property
    def power_action(self):
        if self.snapshot.powered is not None:
            return Action.TURN_OFF if self.snapshot.powered else Action.TURN_ON

    @property
    def changing_power(self):
        return isinstance(self.flow, Running) and self.flow.command in (
            Action.TURN_ON, Action.TURN_OFF,
        )

    @property
    def show_networks(self):
        return (self.snapshot.powered is True and not self.changing_power
                and not isinstance(self.flow, Password))

    @property
    def scan_action(self):
        return Action.SCAN if self.show_networks else None

    def allows(self, action):
        if isinstance(self.flow, Password):
            return action == Action.CANCEL or (action == Action.JOIN and self.flow.valid)
        if not isinstance(self.flow, Browsing) or action is None:
            return False
        if action == self.power_action:
            return True
        return self.show_networks and (action == Action.SCAN or action in self.snapshot.networks)

    def select(self, action):
        if not self.allows(action):
            return self
        if action == Action.CANCEL:
            return replace(self, flow=Browsing())
        if action == Action.JOIN:
            return replace(self, flow=Running(self.flow.network, self.flow.value))
        if isinstance(action, Network) and not (action.connected or action.profile):
            if action.security in (Security.PSK, Security.SAE):
                return replace(self, flow=Password(action))
        return replace(self, flow=Running(action))

    def edit(self, key):
        if not isinstance(self.flow, Password):
            return self
        value = self.flow.value
        value = value[:-1] if key == "\b" else (value + key)[:64]
        return replace(self, flow=Password(self.flow.network, value))

    def scroll(self, step):
        if not isinstance(self.flow, Browsing):
            return self
        end = max(0, len(self.snapshot.networks) - PAGE)
        return replace(self, offset=max(0, min(self.offset + step, end)))

    def polled(self, snapshot, now):
        if isinstance(self.flow, Running):
            return self
        if snapshot.adapter != self.snapshot.adapter or self.snapshot.device != snapshot.device:
            return MenuState(snapshot)
        if isinstance(self.flow, Password):
            if snapshot.current and snapshot.current.path == self.flow.network.path:
                return MenuState(snapshot)
            if not any(n.path == self.flow.network.path for n in snapshot.networks):
                return MenuState(snapshot, Browsing("Network no longer in range. Refresh to retry.", now + 7))
            return replace(self, snapshot=snapshot)
        # Preserve row positions during routine signal updates. An explicit
        # refresh or connection change restores the signal-based ordering.
        if snapshot.powered and self.snapshot.networks:
            order = {n.path: i for i, n in enumerate(self.snapshot.networks)}
            rows = sorted(snapshot.networks, key=lambda n: (
                not n.connected, not n.profile, order.get(n.path, len(order)),
            ))
            snapshot = replace(snapshot, networks=tuple(rows))
        flow = self.flow if now < self.flow.expires else Browsing()
        return MenuState(snapshot, flow, self.offset).scroll(0)

    def finished(self, snapshot, now, error=""):
        if error:
            return MenuState(snapshot, Browsing(error, now + 7), self.offset).scroll(0)
        return MenuState(snapshot)
