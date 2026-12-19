"""Shared Qtile layout and input for Bluetooth and Wi-Fi popups."""

import theme
from components.button import Toggle, button, header, label
from components.menu import LiveMenu


class RadioMenu(LiveMenu):
    def __init__(self, qtile, title, symbol, color, slots, extra):
        self.title, self.close = header(title, self.kill, symbol=symbol, color=color, span=5)
        self.power = Toggle(lambda: self.choose(self.state.power_action), row=0, col=5, col_span=6)
        self.section = label("", 1, span=7, markup=True)
        self.scan = button("", 1, lambda: self.choose(self.state.scan_action),
                           col=7, span=5, markup=True, size=15, bold=True)
        self.message = label("", 1, size=14, color=theme.SUBTLE, markup=True, h_align="center")
        self.slots = slots
        self.all_controls = [
            self.title, self.power, self.close, self.section, self.scan,
            self.message, *extra, *slots,
        ]
        super().__init__(qtile, 3 + len(slots), self.all_controls, width=462, row_height=54,
                         initial_focus=None)

    def _configure(self, qtile=None):
        super()._configure(qtile)
        self.render()

    def set_state(self, state):
        if self.configured and not self.finalized and state != self.state:
            self.state = state
            self.render()

    def process_button_click(self, x, y, button):
        if button in (4, 5):
            self.set_state(self.state.scroll(-1 if button == 4 else 1))
        else:
            super().process_button_click(x, y, button)

    def process_key_press(self, keycode):
        if keycode == ord(" ") and self._focused is self.power:
            return self.choose(self.state.power_action)
        if keycode in self.keys["down"] and self._focused is self.slots[-1]:
            return self.set_state(self.state.scroll(1))
        if keycode in self.keys["up"] and self._focused is self.slots[0] and self.state.offset:
            return self.set_state(self.state.scroll(-1))
        super().process_key_press(keycode)

    def show_power(self, text):
        state = self.state
        self.power.bind(text, state.snapshot.powered, enabled=state.allows(state.power_action),
                        pending=state.changing_power)
        # Only visible controls take part in painting, hit testing and navigation.
        self.controls = [self.title, self.power, self.close]

    def show_scan(self, section, text, *, scanning=False):
        self.section.text = section
        self.scan.can_focus = self.state.allows(self.state.scan_action)
        self.scan.background = theme.SURFACE if scanning else theme.CYAN
        self.scan.foreground = theme.YELLOW if scanning else theme.DESKTOP
        self.scan.highlight = theme.FOCUS if scanning else theme.TEAL
        self.scan.foreground_highlighted = self.scan.foreground
        self.scan.text = text
        self.controls.extend((self.section, self.scan))

    def show_message(self, text, row):
        self.message.offsety = self.title.offsety + round(row * self.row_height)
        self.message.text = text
        self.controls.append(self.message)

    def finish(self, rows):
        self.focusable_controls = [c for c in self.controls if c.can_focus]
        self.update_focus()
        height = round(2 * self.margin + rows * self.row_height)
        if height != self.popup.height:
            self.popup.height = height
            self.popup.place()
        self.draw()
        if self.qtile.core.name == "x11":
            self.qtile.core.flush()

    def update_focus(self):
        if self._focused not in self.focusable_controls or self._focused is self.close:
            for control in (self.scan, self.power, self.close):
                if control in self.focusable_controls:
                    control.focus()
                    break

    def finalize(self):
        self.configured = False
        self.controls = self.all_controls
        super().finalize()
