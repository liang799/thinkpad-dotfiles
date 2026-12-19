"""NetworkManager Wi-Fi control over the system bus. Only the bar uses nmcli."""

import asyncio

from dbus_fast import BusType, Message, MessageType, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.errors import DBusFastError

from services import wifi_state as wifi
from services.commands import output

NM = "org.freedesktop.NetworkManager"
ROOT = "/org/freedesktop/NetworkManager"
PROPS = "org.freedesktop.DBus.Properties"
DEVICE = NM + ".Device"
WIRELESS = DEVICE + ".Wireless"
ACTIVE = NM + ".Connection.Active"
PROFILE = NM + ".Settings.Connection"
WLAN = "802-11-wireless"
SECURITY = WLAN + "-security"
ERRORS = (OSError, EOFError, DBusFastError, RuntimeError)


def label():
    rows = output("nmcli", "-t", "-e", "no", "-f", "TYPE,NAME", "connection", "show", "--active")
    wired = "Offline"
    for row in rows.splitlines():
        kind, _, name = row.partition(":")
        if kind in {WLAN, "wifi"}:
            return name[:13]
        if kind in {"802-3-ethernet", "ethernet"}:
            wired = name[:13]
    return wired


def values(properties):
    return {key: variant.value for key, variant in properties.items()}


def security(ap):
    # NM80211ApSecurityFlags from libnm/nm-dbus-interface.h.
    flags = ap["RsnFlags"] | ap["WpaFlags"]
    if flags & (0x200 | 0x2000):
        return wifi.Security.ENTERPRISE
    if flags & 0x400:
        return wifi.Security.SAE
    if flags & 0x100:
        return wifi.Security.PSK
    if flags & (0x800 | 0x1000):
        return wifi.Security.OWE
    return wifi.Security.OTHER if ap["Flags"] & 1 else wifi.Security.OPEN


def networks(objects, wireless, active, profiles):
    """Group equivalent access points, preferring the active one, then signal."""
    best = {}
    for path in wireless["AccessPoints"]:
        ap = values(objects.get(path, {}).get(NM + ".AccessPoint", {}))
        if not ap or not ap["Ssid"]:
            continue
        ssid = bytes(ap["Ssid"])
        name = "".join(c for c in ssid.decode(errors="replace") if c.isprintable())
        kind = security(ap)
        profile = profiles.get((ssid, kind), "")
        connection = active if path == wireless["ActiveAccessPoint"] else ""
        item = wifi.Network(path, name or "Unnamed network", ap["Strength"], kind, profile, connection)
        key = ssid, kind
        old = best.get(key)
        if old is None or (item.connected, item.strength) > (old.connected, old.strength):
            best[key] = item
    return tuple(sorted(best.values(), key=lambda n: (
        not n.connected, not n.profile, -n.strength, n.name.casefold(),
    )))


class Radio:
    def __init__(self):
        self.bus = None

    async def call(self, path, interface, method, signature="", body=None):
        msg = Message(destination=NM, path=path, interface=interface, member=method,
                      signature=signature, body=body or [])
        reply = await asyncio.wait_for(self.bus.call(msg), 6)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.error_name)
        return reply.body

    async def get(self, path, interface, name):
        value, = await self.call(path, PROPS, "Get", "ss", [interface, name])
        return value.value

    async def profiles(self, paths):
        saved = {}
        for path in paths:
            try:
                settings, = await self.call(path, PROFILE, "GetSettings")
            except RuntimeError:
                continue  # Profiles may disappear or belong to another user.
            if WLAN not in settings or "ssid" not in settings[WLAN]:
                continue
            ssid = bytes(settings[WLAN]["ssid"].value)
            method = values(settings.get(SECURITY, {})).get("key-mgmt")
            kinds = {
                None: (wifi.Security.OPEN,),
                "wpa-psk": (wifi.Security.PSK, wifi.Security.SAE),
                "sae": (wifi.Security.SAE,),
                "owe": (wifi.Security.OWE,),
                "wpa-eap": (wifi.Security.ENTERPRISE,),
                "wpa-eap-suite-b-192": (wifi.Security.ENTERPRISE,),
            }.get(method, (wifi.Security.OTHER,))
            for kind in kinds:
                saved.setdefault((ssid, kind), path)
        return saved

    async def refresh(self):
        if self.bus is None:
            self.bus = await asyncio.wait_for(MessageBus(bus_type=BusType.SYSTEM).connect(), 4)
        objects, = await self.call("/org/freedesktop", "org.freedesktop.DBus.ObjectManager",
                                   "GetManagedObjects")
        manager = values(objects[ROOT][NM])
        radios = [p for p in manager["Devices"] if WIRELESS in objects.get(p, {})]
        if not radios:
            return wifi.Snapshot(wifi.Adapter.MISSING)
        path = next((p for p in radios if objects[p][DEVICE]["State"].value == 100), radios[0])
        device = values(objects[path][DEVICE])
        if not (manager["NetworkingEnabled"] and manager["WirelessHardwareEnabled"]):
            return wifi.Snapshot(wifi.Adapter.BLOCKED)
        if not manager["WirelessEnabled"]:
            return wifi.Snapshot(wifi.Adapter.OFF, path, device["Interface"])

        wireless = values(objects[path][WIRELESS])
        profiles = await self.profiles(device["AvailableConnections"])
        active = device["ActiveConnection"] if device["State"] == 100 else ""
        ip = values(objects.get(device["Ip4Config"], {}).get(NM + ".IP4Config", {}))
        addresses = ip.get("AddressData", [])
        address = addresses[0]["address"].value if addresses else ""
        return wifi.Snapshot(wifi.Adapter.ON, path, device["Interface"], address,
                             networks(objects, wireless, active, profiles))

    async def perform(self, snapshot, request):
        if self.bus is None:
            raise RuntimeError("NetworkManager disconnected")
        command = request.command
        device = snapshot.device
        if command in (wifi.Action.TURN_ON, wifi.Action.TURN_OFF):
            enabled = command == wifi.Action.TURN_ON
            await self.call(ROOT, PROPS, "Set", "ssv", [NM, "WirelessEnabled", Variant("b", enabled)])
            async with asyncio.timeout(5):
                while await self.get(ROOT, NM, "WirelessEnabled") != enabled:
                    await asyncio.sleep(0.2)
        elif command == wifi.Action.SCAN:
            before = await self.get(device, WIRELESS, "LastScan")
            await self.call(device, WIRELESS, "RequestScan", "a{sv}", [{}])
            async with asyncio.timeout(15):
                while await self.get(device, WIRELESS, "LastScan") == before:
                    await asyncio.sleep(0.5)
        elif command.connected:
            # Target the exact active connection, even if Wi-Fi has since roamed.
            await self.call(ROOT, NM, "DeactivateConnection", "o", [command.active])
            async with asyncio.timeout(10):
                while await self.get(device, DEVICE, "ActiveConnection") == command.active:
                    await asyncio.sleep(0.25)
        else:
            await self.connect(device, command, request.password)

    async def connect(self, device, network, password):
        if network.profile:
            active, = await self.call(ROOT, NM, "ActivateConnection", "ooo",
                                      [network.profile, device, network.path])
        else:
            # NetworkManager completes the profile from the selected access point.
            # Keep a new profile volatile until authentication succeeds.
            settings = {}
            if password:
                method = "sae" if network.security == wifi.Security.SAE else "wpa-psk"
                settings[SECURITY] = {"key-mgmt": Variant("s", method), "psk": Variant("s", password)}
            profile, active, _ = await self.call(
                ROOT, NM, "AddAndActivateConnection2", "a{sa{sv}}ooa{sv}",
                [settings, device, network.path, {"persist": Variant("s", "volatile")}],
            )

        async with asyncio.timeout(40):
            while True:
                state = await self.get(active, ACTIVE, "State")
                if state == 2:  # NM_ACTIVE_CONNECTION_STATE_ACTIVATED
                    break
                if state >= 3:
                    raise RuntimeError("ActivationFailed")
                await asyncio.sleep(0.5)
        if not network.profile:
            try:
                await self.call(profile, PROFILE, "Save")
            except RuntimeError:
                raise RuntimeError("NotSaved") from None

    def close(self):
        if self.bus is not None:
            self.bus.disconnect()
            self.bus = None
