"""Translate Qtile events to menu transitions and paint the resulting state."""

from collections import Counter
from time import monotonic

import theme
from components.button import button
from components.device import DeviceRow
from components.radio import RadioMenu
from services.bluetooth import ERRORS, Radio, summary
from services import bluetooth_state as bt
from widgets import bluetooth_view as view


class BluetoothMenu(RadioMenu):
    def __init__(self, qtile):
        self.state = bt.MenuState()
        self.radio = Radio(self.prompt, self.paired)
        self.decline = button("Decline", 2, lambda: self.choose(bt.Action.DECLINE),
                              span=6, color=theme.RED)
        self.confirm = button("Confirm", 2, lambda: self.choose(bt.Action.CONFIRM),
                              col=6, span=6, bold=True)
        slots = [DeviceRow(i + 2, self.choose) for i in range(bt.PAGE)]
        super().__init__(qtile, "Bluetooth", "", theme.CYAN, slots, [self.decline, self.confirm])

    def choose(self, action):
        if not self.state.allows(action):
            return
        # A pairing reply must unblock the operation already running in LiveMenu.
        if action == bt.Action.DECLINE:
            self.radio.answer(None)
        elif action == bt.Action.CONFIRM:
            prompt = self.state.flow
            self.radio.answer(prompt.code if prompt.editing else True)
        else:
            self.set_state(self.state.start(action))
            self.request(action)

    def prompt(self, question, code=""):
        self.set_state(self.state.prompt(question, code))

    def paired(self):
        self.set_state(self.state.paired())

    async def refresh(self, action):
        error = ""
        if action is not None:
            try:
                await self.radio.perform(action)
            except ERRORS as exc:
                error = view.failure(exc)
        try:
            snapshot = await self.radio.refresh()
        except ERRORS:
            self.radio.disconnect()
            snapshot = self.radio.snapshot

        if action is None:
            self.set_state(self.state.polled(snapshot, monotonic()))
        else:
            self.set_state(self.state.finished(snapshot, monotonic(), error))
        self.interval = 1 if snapshot.adapter == bt.Adapter.SCANNING else 2
        self.qtile.widgets_map["bluetooth"].update(summary(snapshot.powered, snapshot.connected))

    def process_key_press(self, keycode):
        flow = self.state.flow
        if keycode in self.keys["select"] and isinstance(flow, bt.Running):
            return
        if isinstance(flow, bt.Asking) and flow.editing:
            if keycode == self.qtile.core.keysym_from_name("BackSpace"):
                return self.set_state(self.state.edit("\b"))
            if 32 <= keycode <= 126:
                return self.set_state(self.state.edit(chr(keycode)))
            if keycode in self.keys["select"] and not flow.code:
                return
        super().process_key_press(keycode)

    def render(self):
        state = self.state
        self.show_power(view.power_label(state))
        rows = 1
        if state.scan_action:
            self.show_scan(view.section(state), view.scan_label(state),
                           scanning=state.scan_action == bt.Action.STOP)
            rows += 1

        message = view.message(state)
        if message and state.target:
            self.show_message(message, rows)
            rows += 1
        if state.needs_answer:
            self.confirm.can_focus = state.allows(bt.Action.CONFIRM)
            self.confirm.foreground = theme.CYAN if self.confirm.can_focus else theme.DIM
            self.controls.extend((self.decline, self.confirm))
            rows += 1
        if state.show_devices:
            rows += self.show_devices()
        if message and not state.target:
            self.show_message(message, rows)
            rows += 1

        self.finish(rows)

    def show_devices(self):
        state = self.state
        devices = state.snapshot.devices
        visible = devices[state.offset:state.offset + bt.PAGE]
        target = state.target
        names = Counter(d.name.casefold() for d in devices)
        for slot, device in zip(self.slots, visible):
            selected = target and device.path == target.path
            slot.bind(
                device, progress=view.progress(target) if selected else "",
                enabled=state.allows(device), duplicate=names[device.name.casefold()] > 1,
            )
            self.controls.append(slot)
        return len(visible)

    def update_focus(self):
        if self.state.needs_answer:
            flow = self.state.flow
            if flow.editing and flow.code:
                self.confirm.focus()
            elif self._focused not in (self.decline, self.confirm) or not self.confirm.can_focus:
                self.decline.focus()
        else:
            super().update_focus()

    def finalize(self):
        super().finalize()
        self.radio.disconnect()
