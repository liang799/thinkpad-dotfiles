"""Format a Bluetooth menu state for Qtile. No widget mutations or I/O."""

from html import escape

import theme
from components.icon import icon
from services import bluetooth_state as bt


def power_label(state):
    match state.flow:
        case bt.Running(bt.Action.TURN_ON):
            return "Turning on…"
        case bt.Running(bt.Action.TURN_OFF):
            return "Turning off…"
    match state.snapshot.adapter:
        case bt.Adapter.LOADING:
            return "Checking…"
        case bt.Adapter.MISSING:
            return "No adapter"
        case bt.Adapter.UNAVAILABLE:
            return "Unavailable"
        case bt.Adapter.OFF:
            return "Off"
    count = state.snapshot.connected
    return f"{count} connected" if count else "On"


def scan_label(state):
    match state.flow:
        case bt.Running(bt.Action.SEARCH):
            return "Starting…"
        case bt.Running(bt.Action.STOP):
            return "Stopping…"
    if state.scan_action == bt.Action.STOP:
        return icon("", theme.YELLOW, 13) + f"   Stop  ·  {state.snapshot.remaining}s"
    return icon("", theme.DESKTOP, 15) + "   Search nearby"


def section(state):
    devices = state.snapshot.devices
    if state.snapshot.adapter == bt.Adapter.SCANNING:
        title = "Looking for devices…"
    elif state.snapshot.adapter == bt.Adapter.RESULTS:
        title = "Devices" if devices else "No devices found"
    else:
        title = "My devices" if devices else "Add a device"

    if len(devices) > bt.PAGE:
        detail = f"{state.offset + 1}–{state.offset + bt.PAGE} of {len(devices)}   ·   Scroll for more"
    elif not devices:
        detail = "Put your device in pairing mode."
    else:
        paired = sum(d.paired for d in devices)
        nearby = sum(not d.paired and not d.connected for d in devices)
        counts = [f"{paired} paired"] if paired else []
        if nearby:
            counts.append(f"{nearby} nearby")
        detail = "   ·   ".join(counts) or "Connected devices"
    return f'<b>{title}</b>\n<span size="small" foreground="{theme.SUBTLE}">{detail}</span>'


def progress(device):
    if device.connected:
        return "Disconnecting…"
    return "Connecting…" if device.paired else "Pairing…"


def pairing_note(prompt):
    code = escape(prompt.code)
    match prompt.question:
        case bt.Question.DISPLAY:
            return f"Type <b>{code}</b> on the device, then press Enter."
        case bt.Question.MATCH:
            return f"Does the device also show <b>{code}</b>?"
        case bt.Question.PIN | bt.Question.PASSKEY:
            name = "PIN" if prompt.question == bt.Question.PIN else "passkey"
            return f"Enter the device’s {name}    <b>{'•' * len(code)}▏</b>"
        case bt.Question.SERVICE:
            return "Allow this device to use a Bluetooth service?"
        case bt.Question.PAIR:
            return "Allow pairing with this device?"


def message(state):
    if state.target:
        name = escape(state.target.name)
        detail = pairing_note(state.flow) if isinstance(state.flow, bt.Asking) else progress(state.target)
        return f"<b>{name}</b>\n{detail}"
    if isinstance(state.flow, bt.Browsing) and state.flow.notice:
        color = theme.RED if state.flow.error else theme.GREEN
        return f'<span foreground="{color}">{escape(state.flow.notice)}</span>'
    if state.snapshot.adapter == bt.Adapter.UNAVAILABLE:
        return "Bluetooth service unavailable. Retrying…"
    return ""


def failure(error):
    reason = str(error).split(".")[-1]
    if reason in ("NotReady", "Blocked"):
        return "Check Bluetooth power and airplane mode."
    if reason in ("UnknownObject", "DeviceUnavailable", "DoesNotExist"):
        return "Device no longer available. Search again."
    if reason in ("AuthenticationCanceled", "AuthenticationRejected", "Rejected"):
        return "Pairing canceled. Select the device to try again."
    if reason.startswith("Authentication"):
        return "Pairing failed. Check the code and pairing mode."
    if reason == "InProgress":
        return "Bluetooth is busy. Try again in a moment."
    if isinstance(error, TimeoutError):
        return "Request timed out. Check the device and try again."
    return "Couldn’t complete the request. Check the device and retry."
