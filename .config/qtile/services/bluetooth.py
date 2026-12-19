"""One private BlueZ connection per popup. Publish immutable adapter snapshots."""

import asyncio
import math
import time
import unicodedata

from dbus_fast import BusType, Message, MessageType, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.errors import DBusFastError

from services import bluetooth_state as bt
from services.commands import output
from services.pairing import PairingAgent

ADAPTER = "org.bluez.Adapter1"
DEVICE = "org.bluez.Device1"
BATTERY = "org.bluez.Battery1"
SCAN_SECONDS = 20
AGENT_PATH = "/org/qtile/BluetoothAgent"
ERRORS = (DBusFastError, OSError, RuntimeError, EOFError)


def summary(powered, count):
    if powered is None:
        return "N/A"
    if not powered:
        return "Off"
    return f"On · {count}" if count else "On"


def label():
    state = output("bluetoothctl", "show")
    if "Powered: yes" not in state:
        return summary(False if state else None, 0)
    rows = output("bluetoothctl", "devices", "Connected").splitlines()
    return summary(True, sum(row.startswith("Device ") for row in rows))


def safe_name(device):
    raw = device.get("Alias") or device.get("Name")
    address = device.get("Address", "")
    if not raw or raw.replace("-", ":") == address:
        return "Unnamed device · " + address.replace(":", "")[-4:]
    clean = "".join(c for c in raw if not unicodedata.category(c).startswith("C"))
    return " ".join(clean.split())[:90] or "Unnamed device"


def devices(objects, adapter, previous, mode):
    """Keep discovered devices in arrival order while BlueZ retains their paths."""
    order = {device.path: i for i, device in enumerate(previous)}
    found = []
    for path, interfaces in objects.items():
        if not path.startswith(adapter + "/") or DEVICE not in interfaces:
            continue
        dev = {k: v.value for k, v in interfaces[DEVICE].items()}
        connected = dev.get("Connected", False)
        paired = dev.get("Paired", False) or dev.get("Bonded", False)
        discovered = mode == bt.Adapter.SCANNING and "RSSI" in dev
        if connected or paired or discovered or path in order:
            pct = interfaces.get(BATTERY, {}).get("Percentage")
            found.append(bt.Device(
                path, safe_name(dev), dev.get("Icon", ""), paired, connected,
                pct.value if pct is not None else None,
            ))

    def position(device):
        # Connected first. During and after discovery, put new devices above saved ones.
        searching = mode in (bt.Adapter.SCANNING, bt.Adapter.RESULTS)
        saved_priority = device.paired if searching else not device.paired
        return not device.connected, saved_priority, order.get(device.path, len(order))

    return tuple(sorted(found, key=position))


class Radio:
    def __init__(self, prompt, paired):
        self.prompt = prompt
        self.paired = paired
        self.bus = self.agent = self.path = None
        self.deadline = 0
        self.snapshot = bt.Snapshot()

    async def call(self, path, interface, member, signature="", body=None, *, timeout=5, ignore=None):
        msg = Message(
            destination="org.bluez", path=path, interface=interface,
            member=member, signature=signature, body=body or [],
        )
        reply = await asyncio.wait_for(self.bus.call(msg), timeout)
        if reply.message_type == MessageType.ERROR and reply.error_name != ignore:
            raise RuntimeError(reply.error_name)
        return reply.body

    async def refresh(self):
        if self.deadline and time.monotonic() >= self.deadline:
            await self.stop()
        if self.bus is None:
            self.bus = await asyncio.wait_for(MessageBus(bus_type=BusType.SYSTEM).connect(), 4)
        objects, = await self.call("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
        adapter = next((p for p in sorted(objects) if ADAPTER in objects[p]), None)
        if not adapter or not objects[adapter][ADAPTER]["Powered"].value:
            self.deadline = 0
            self.snapshot = bt.Snapshot(bt.Adapter.OFF if adapter else bt.Adapter.MISSING)
        else:
            previous = self.snapshot if adapter == self.path else bt.Snapshot()
            if adapter != self.path:
                self.deadline = 0
            mode = previous.adapter if previous.powered else bt.Adapter.IDLE
            entries = devices(objects, adapter, previous.devices, mode)
            remaining = max(0, math.ceil(self.deadline - time.monotonic()))
            self.snapshot = bt.Snapshot(mode, entries, remaining)
        self.path = adapter
        return self.snapshot

    async def perform(self, command):
        if self.bus is None or not self.path:
            raise RuntimeError("Bluetooth adapter disconnected")
        match command:
            case bt.Action.SEARCH:
                await self.call(self.path, ADAPTER, "StartDiscovery")
                self.deadline = time.monotonic() + SCAN_SECONDS
                saved = tuple(d for d in self.snapshot.devices if d.paired or d.connected)
                self.snapshot = bt.Snapshot(bt.Adapter.SCANNING, saved, SCAN_SECONDS)
            case bt.Action.STOP:
                await self.stop()
            case bt.Action.TURN_ON | bt.Action.TURN_OFF:
                await self.stop()
                await self.call(
                    self.path, "org.freedesktop.DBus.Properties", "Set", "ssv",
                    [ADAPTER, "Powered", Variant("b", command == bt.Action.TURN_ON)],
                )
            case bt.Device():
                await self.activate(command)

    async def stop(self):
        if self.deadline:
            await self.call(self.path, ADAPTER, "StopDiscovery")
            self.deadline = 0
            self.snapshot = bt.Snapshot(bt.Adapter.RESULTS, self.snapshot.devices)

    async def register_agent(self):
        agent = PairingAgent(self.prompt)
        self.bus.export(AGENT_PATH, agent)
        try:
            await self.call(
                "/org/bluez", "org.bluez.AgentManager1", "RegisterAgent",
                "os", [AGENT_PATH, "KeyboardDisplay"],
            )
        except Exception:
            self.bus.unexport(AGENT_PATH)
            raise
        self.agent = agent

    async def activate(self, device):
        # A poll may have completed since the click. Never invert the user's action.
        current = self.snapshot.find(device.path)
        if not current:
            raise RuntimeError("DeviceUnavailable")
        if current.connected != device.connected:
            return
        await self.stop()
        if device.connected:
            await self.call(device.path, DEVICE, "Disconnect", timeout=15)
            return
        if not current.paired and self.agent is None:
            await self.register_agent()
        if self.agent:
            self.agent.device = device.path
        try:
            if not current.paired:
                try:
                    await self.call(device.path, DEVICE, "Pair", timeout=90,
                                    ignore="org.bluez.Error.AlreadyExists")
                except TimeoutError:
                    await self.call(device.path, DEVICE, "CancelPairing")
                    raise
            if not device.paired:
                self.paired()
            # Pair may open the transport without connecting all profiles.
            await self.call(device.path, DEVICE, "Connect", timeout=35,
                            ignore="org.bluez.Error.AlreadyConnected")
        finally:
            if self.agent:
                self.agent.device = None
                self.agent.answer()

    def answer(self, value):
        if self.agent:
            self.agent.answer(value)

    def disconnect(self):
        # Closing our private bus releases its discovery request and agent.
        if self.agent:
            self.agent.device = None
            self.agent.answer()
        if self.bus:
            self.bus.disconnect()
        self.bus = self.agent = self.path = None
        self.deadline = 0
        self.snapshot = bt.Snapshot(bt.Adapter.UNAVAILABLE)
