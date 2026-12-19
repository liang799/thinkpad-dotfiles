"""Labels and actions for each Wi-Fi menu state."""

from html import escape

import theme
from components.icon import icon
from services import wifi_state as wifi


def power_label(state):
    if state.changing_power:
        return "Turning on…" if state.flow.command == wifi.Action.TURN_ON else "Turning off…"
    if isinstance(state.flow, wifi.Password):
        return "On"
    if isinstance(state.flow, wifi.Running) and isinstance(state.flow.command, wifi.Network):
        return "Disconnecting…" if state.flow.command.connected else "Connecting…"
    if state.snapshot.current:
        return "Connected"
    return {
        wifi.Adapter.LOADING: "Checking…",
        wifi.Adapter.UNAVAILABLE: "Unavailable",
        wifi.Adapter.MISSING: "No adapter",
        wifi.Adapter.BLOCKED: "Blocked",
        wifi.Adapter.OFF: "Off",
        wifi.Adapter.ON: "On",
    }[state.snapshot.adapter]


def section(state):
    snapshot = state.snapshot
    count = len(snapshot.networks)
    title = "Wi-Fi networks" if count else "No networks found"
    if count > wifi.PAGE:
        title = f"Networks   ·   {state.offset + 1}–{state.offset + wifi.PAGE} of {count}"
    if snapshot.current:
        detail = f"{snapshot.interface}   ·   {snapshot.address or 'No IPv4 address'}"
    else:
        detail = f"{snapshot.interface}   ·   Not connected"
    return f'<b>{title}</b>\n<span size="small" foreground="{theme.SUBTLE}">{escape(detail)}</span>'


def scan_label(scanning):
    if scanning:
        return icon("", theme.YELLOW, 15) + "   Scanning…"
    return icon("", theme.DESKTOP, 15) + "   Refresh"


def network_row(network, flow):
    details = [f"{network.strength}%", network.security.value]
    if network.connected:
        details.insert(0, "Connected")
        action = "Disconnect"
    elif network.profile:
        details.insert(0, "Saved")
        action = "Connect"
    else:
        action = "Set up…" if network.needs_setup else "Join"
    progress = ""
    if isinstance(flow, wifi.Running) and flow.command == network:
        progress = "Disconnecting…" if network.connected else "Connecting…"
    return "   ·   ".join(details), action, progress


def message(state):
    if state.snapshot.adapter == wifi.Adapter.BLOCKED:
        return "Check airplane mode or the wireless switch."
    if state.snapshot.adapter == wifi.Adapter.UNAVAILABLE:
        return "NetworkManager unavailable. Retrying…"
    if isinstance(state.flow, wifi.Browsing) and state.flow.notice:
        return f'<span foreground="{theme.RED}">{escape(state.flow.notice)}</span>'
    return ""


def failure(error, command):
    if "PermissionDenied" in str(error) or "AccessDenied" in str(error):
        return "NetworkManager denied this request."
    if str(error) == "NotSaved":
        return "Connected, but the network couldn’t be saved."
    if command == wifi.Action.SCAN:
        return "Couldn’t refresh. Try again in a few seconds."
    if isinstance(command, wifi.Network):
        if command.connected:
            return "Couldn’t disconnect. Try again."
        if command.profile:
            return "Couldn’t connect. Check settings with Super+Shift+N."
        return "Couldn’t join. Check the network and try again."
    return "Couldn’t change Wi-Fi power. Check airplane mode."
