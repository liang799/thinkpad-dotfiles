"""A common volume track for the interactive popup and media-key indicator."""

from qtile_extras.popup import PopupGridLayout, PopupSlider

import theme
from components.button import capsule, label


def speaker(state):
    if state.level is None or state.muted:
        return "󰝟"
    if not state.level:
        return ""
    return "" if state.level < 50 else ""


def accent(state):
    if state.level is None:
        return theme.DIM
    return theme.YELLOW if state.muted else theme.CYAN


def percent(state):
    return "—" if state.level is None else f"{state.level}%"


class VolumeSlider(PopupSlider):
    def __init__(self, on_level=None, **options):
        super().__init__(max_value=100, end_margin=13 if on_level else 5,
                         can_focus=False, **options)
        self.on_level = on_level
        self.enabled = False
        self.muted = False

    def bind(self, state):
        self.enabled = state.level is not None
        self.muted = state.muted
        self._value = self._check_value(state.level)
        if not self.enabled:
            self._drag = False

    def button_press(self, x, y, button):
        if button == 1 and self.enabled and self.on_level:
            self._drag = True
            self.pointer_motion(x, y)

    def pointer_motion(self, x, y):
        if self._drag:
            self.on_level(100 * (x - self.end_margin) / self.bar_length)

    def button_release(self, x, y, button):
        if button == 1 and self._drag:
            self.pointer_motion(x, y)
            self._drag = False

    def paint(self):
        mid = self.height // 2
        left = self.end_margin
        length = round(self.bar_length * self.percentage)
        fill = theme.DIM if self.muted else theme.CYAN
        capsule(self.drawer, left - 4, mid - 4, self.bar_length + 8, 8, theme.FOCUS)
        if length:
            capsule(self.drawer, left - 4, mid - 4, length + 8, 8, fill)
        if self.on_level and self.enabled:
            x = left + length
            capsule(self.drawer, x - 11, mid - 11, 22, 22, theme.DESKTOP)
            capsule(self.drawer, x - 9, mid - 9, 18, 18, theme.TEXT)
            capsule(self.drawer, x - 4, mid - 4, 8, 8, fill)


class VolumeOSD(PopupGridLayout):
    """A passive, non-focusing popup reused throughout a key repeat."""

    def __init__(self, qtile):
        self.symbol = label("", 0, span=2, size=22, h_align="center")
        self.symbol.font = theme.ICONS
        self.track = VolumeSlider(row=0, col=2, col_span=7.5)
        self.level = label("", 0, col=9.5, span=2.5, size=15, bold=True, h_align="center")
        super().__init__(
            qtile, rows=1, cols=12, controls=[self.symbol, self.track, self.level],
            width=338, height=62, margin=12, background=theme.BACKGROUND,
            border=theme.FOCUS, border_width=1, hide_on_timeout=1.2,
        )

    def display(self, state):
        if self.configured:
            self._set_autohide()
            return
        self._configure()
        self.render(state)
        screen = self.qtile.current_screen
        self.show(x=(screen.width - self.width) // 2, y=int(screen.height * 0.68) - self.height // 2)
        self.qtile.call_soon(self.draw)

    def render(self, state):
        self.symbol.foreground = accent(state)
        self.symbol.text = speaker(state)
        self.level.text = percent(state)
        self.track.bind(state)
        self.draw()
        if self.qtile.core.name == "x11":
            self.qtile.core.flush()

    def kill(self):
        if self._autohide_timer:
            self._autohide_timer.cancel()
        if not self.finalized:
            super().kill()
