"""NetworkManager popup for the Wi-Fi indicator and Genome dashboard."""

import asyncio
from html import escape
from time import monotonic

import theme
from components.button import button, label
from components.device import ConnectionRow
from components.radio import RadioMenu
from services import network, wifi_state as wifi
from widgets import wifi_view as view


class WifiMenu(RadioMenu):
    interval = 4

    def __init__(self, qtile):
        self.state = wifi.MenuState()
        self.radio = network.Radio()
        self.entry = label("", 2, size=16, h_align="center", background=theme.SURFACE,
                           highlight_radius=10)
        self.cancel = button("Cancel", 3, lambda: self.choose(wifi.Action.CANCEL),
                             span=6, color=theme.TEXT)
        self.join = button("Join", 3, lambda: self.choose(wifi.Action.JOIN),
                           col=6, span=6, bold=True)
        slots = [ConnectionRow(i + 2, self.choose) for i in range(wifi.PAGE)]
        super().__init__(qtile, "Wi-Fi", "", theme.PURPLE, slots, [self.entry, self.cancel, self.join])

    def choose(self, action):
        if not self.state.allows(action):
            return
        if isinstance(action, wifi.Network) and action.needs_setup:
            self.kill()
            self.qtile.spawn(["alacritty", "-e", "nmtui"])
            return
        self.set_state(self.state.select(action))
        if isinstance(self.state.flow, wifi.Running):
            self.request(self.state.flow)

    async def refresh(self, request):
        error = ""
        if request:
            try:
                await self.radio.perform(self.state.snapshot, request)
            except network.ERRORS as exc:
                error = view.failure(exc, request.command)
        try:
            snapshot = await self.radio.refresh()
        except network.ERRORS:
            self.radio.close()
            snapshot = wifi.Snapshot(wifi.Adapter.UNAVAILABLE)

        # Preserve the wired fallback when Wi-Fi is disabled or disconnected.
        if snapshot.current:
            text = snapshot.current.name[:13]
        else:
            text = await asyncio.to_thread(network.label)
        self.qtile.widgets_map["network"].update(escape(text))
        if request:
            self.set_state(self.state.finished(snapshot, monotonic(), error))
        else:
            self.set_state(self.state.polled(snapshot, monotonic()))

    def process_key_press(self, keycode):
        flow = self.state.flow
        if isinstance(flow, wifi.Password):
            if keycode in self.keys["close"]:
                return self.choose(wifi.Action.CANCEL)
            if keycode == self.qtile.core.keysym_from_name("BackSpace"):
                return self.set_state(self.state.edit("\b"))
            if 32 <= keycode <= 126:
                return self.set_state(self.state.edit(chr(keycode)))
            if keycode in self.keys["select"] and not flow.valid:
                return
        if isinstance(flow, wifi.Running) and keycode in self.keys["select"]:
            return
        super().process_key_press(keycode)

    def render(self):
        state = self.state
        self.show_power(view.power_label(state))
        if isinstance(state.flow, wifi.Password):
            self.show_password(state.flow)
            return self.finish(4)

        rows = 1
        if state.show_networks:
            scanning = isinstance(state.flow, wifi.Running) and state.flow.command == wifi.Action.SCAN
            self.show_scan(view.section(state), view.scan_label(scanning), scanning=scanning)
            rows += 1
            visible = state.snapshot.networks[state.offset:state.offset + wifi.PAGE]
            for slot, item in zip(self.slots, visible):
                detail, action, progress = view.network_row(item, state.flow)
                slot.display(item, "", detail, action, enabled=state.allows(item), progress=progress)
                self.controls.append(slot)
                rows += 1
        message = view.message(state)
        if message:
            self.show_message(message, rows)
            rows += 1
        self.finish(rows)

    def show_password(self, prompt):
        name = escape(prompt.network.name)
        self.show_message(f"<b>{name}</b>\nEnter the Wi-Fi password", 1)
        self.entry.text = "•" * min(32, len(prompt.value)) + "▏"
        self.join.can_focus = prompt.valid
        self.join.foreground = theme.CYAN if prompt.valid else theme.DIM
        self.controls.extend((self.entry, self.cancel, self.join))

    def update_focus(self):
        if isinstance(self.state.flow, wifi.Password):
            (self.join if self.join.can_focus else self.cancel).focus()
        else:
            super().update_focus()

    def finalize(self):
        super().finalize()
        self.pending = None
        self.state = wifi.MenuState()
        self.radio.close()
