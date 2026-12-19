"""BAT0 readings, discharge warnings and power-profiles-daemon."""

from pathlib import Path

from dbus_fast import BusType, Message, MessageType, Variant
from dbus_fast.aio import MessageBus

from services.commands import notify

BATTERY = Path("/sys/class/power_supply/BAT0")
SERVICE = "org.freedesktop.UPower.PowerProfiles"
PATH = "/org/freedesktop/UPower/PowerProfiles"
PLANS = {"power-saver": "Power Saver", "balanced": "Balanced", "performance": "Performance"}


def read(name):
    try:
        return (BATTERY / name).read_text().strip()
    except OSError:
        return ""


def number(name):
    value = read(name)
    return int(value) if value.isdigit() else None


class BatteryLevel:
    """Warn once on entering each low-battery band, rearming on charge."""

    last_warning = 0

    def __call__(self):
        level = number("capacity")
        threshold = 0
        if level is not None and level <= 15 and read("status") == "Discharging":
            threshold = 5 if level <= 5 else 15
        if threshold and threshold != self.last_warning:
            notify("-u", "critical", f"Battery at {level}%", "Connect the charger.")
        self.last_warning = threshold
        return f"{level}%" if level is not None else "—"


def details():
    parts = [read("status") or "Battery unavailable"]
    power = number("power_now")
    if power is not None:
        parts.append(f"{power / 1e6:.1f} W")
    full, design = number("energy_full"), number("energy_full_design")
    if full and design:
        parts.append(f"{full / design:.0%} health")
    return number("capacity"), "   ·   ".join(parts)


async def profiles(set_to=None):
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()

    async def call(method, signature, body):
        message = Message(
            destination=SERVICE,
            path=PATH,
            interface="org.freedesktop.DBus.Properties",
            member=method,
            signature=signature,
            body=body,
        )
        reply = await bus.call(message)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.error_name)
        return reply.body[0] if reply.body else None

    try:
        if set_to in PLANS:
            await call("Set", "ssv", [SERVICE, "ActiveProfile", Variant("s", set_to)])
        props = await call("GetAll", "s", [SERVICE])
        available = {entry["Profile"].value for entry in props["Profiles"].value}
        degraded = props.get("PerformanceDegraded")
        return props["ActiveProfile"].value, available, degraded.value if degraded else ""
    finally:
        bus.disconnect()
