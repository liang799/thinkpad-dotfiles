"""The bar owns the audio connection, even while the sound menu is closed."""

from html import escape

from libqtile.command.base import expose_command
from qtile_extras import widget

import theme
from components.button import button, header, label
from components.icon import icon
from components.menu import Menu
from components.volume import VolumeOSD, VolumeSlider, accent, percent, speaker
from services import audio


class VolumeIndicator(widget.TextBox):
    def __init__(self, terminal, **options):
        self.controller = audio.VolumeController(self.display)
        self.mixer = [terminal, "-e", "wiremix"]
        self.menu = None
        self.osd = None
        super().__init__(self.caption(self.controller.state), **options)
        self.add_callbacks({
            "Button4": lambda: self.adjust(audio.STEP),
            "Button5": lambda: self.adjust(-audio.STEP),
        })

    def timer_setup(self):
        self.controller.start()

    @staticmethod
    def caption(state):
        return icon(speaker(state), accent(state)) + " " + percent(state)

    def display(self, state):
        self.update(self.caption(state))
        if self.menu:
            self.menu.render(state)
        elif self.osd and not self.osd.finalized:
            self.osd.render(state)

    @expose_command()
    def adjust(self, step):
        self.controller.adjust(int(step))
        self.feedback()

    @expose_command()
    def toggle_mute(self):
        self.controller.toggle_mute()
        self.feedback()

    def feedback(self):
        if self.menu:
            return
        if not self.osd or self.osd.finalized:
            self.osd = VolumeOSD(self.qtile)
        self.osd.display(self.controller.state)

    def dismiss_osd(self):
        if self.osd:
            self.osd.kill()
            self.osd = None

    def finalize(self):
        self.controller.stop()
        self.dismiss_osd()
        super().finalize()


class VolumeMenu(Menu):
    def __init__(self, qtile):
        self.indicator = qtile.widgets_map["volume"]
        self.audio = self.indicator.controller
        self.title, close = header("", self.kill, span=8)
        self.level = label("", 0, col=8, span=3, size=24, bold=True, h_align="right")
        self.slider = VolumeSlider(self.audio.set_level, row=1, col=1.5, col_span=9)
        self.minus = button("−", 1, lambda: self.audio.adjust(-audio.STEP), col=0,
                            span=1.5, size=22, color=theme.TEXT, fill=theme.FLOAT)
        self.plus = button("+", 1, lambda: self.audio.adjust(audio.STEP), col=10.5,
                           span=1.5, size=22, color=theme.TEXT, fill=theme.FLOAT)
        self.mute = button("", 2, self.mute_or_retry, span=6, markup=True, size=15, bold=True)
        mixer = button(icon("", theme.CYAN) + "   Mixer   ↗", 2, self.open_mixer, col=6,
                       span=6, markup=True, size=15, bold=True, color=theme.TEXT)
        controls = [self.mute, mixer, self.minus, self.slider, self.plus, self.title, self.level, close]
        super().__init__(qtile, 3, controls, width=414, row_height=52, initial_focus=None)

    def _configure(self, qtile=None):
        super()._configure(qtile)
        self.indicator.dismiss_osd()
        self.indicator.menu = self
        self.render(self.audio.state)
        self.audio.refresh(device=True)

    def render(self, state):
        available = state.level is not None
        heading = "Muted" if state.muted else "Sound"
        device = escape(state.device) if available else "Audio unavailable"
        self.title.foreground = accent(state)
        self.title.text = (f'{icon(speaker(state), accent(state), 19)}  {heading}\n'
                           f'<span foreground="{theme.SUBTLE}" size="small" weight="normal">{device}</span>')
        self.level.foreground = theme.SUBTLE if state.muted else theme.TEXT
        self.level.text = percent(state)
        self.slider.bind(state)
        self.minus.foreground = theme.TEXT if state.level else theme.DIM
        self.plus.foreground = theme.TEXT if available and state.level < 100 else theme.DIM
        self.mute.foreground = theme.DESKTOP if state.muted else theme.TEXT
        self.mute.background = theme.YELLOW if state.muted else theme.SURFACE
        self.mute.highlight = theme.TEXT if state.muted else theme.FOCUS
        if not available:
            self.mute.text = icon("", theme.CYAN) + "   Retry"
        elif state.muted:
            self.mute.text = icon("", theme.DESKTOP) + "   Unmute"
        else:
            self.mute.text = icon("󰝟", theme.CYAN) + "   Mute"
        self.draw()
        if self.qtile.core.name == "x11":
            self.qtile.core.flush()

    def mute_or_retry(self):
        if self.audio.state.level is None:
            self.audio.refresh(device=True)
        else:
            self.audio.toggle_mute()

    def open_mixer(self):
        self.kill()
        self.qtile.spawn(self.indicator.mixer)

    def process_button_click(self, x, y, button):
        if button in (4, 5):
            return self.audio.adjust(audio.STEP if button == 4 else -audio.STEP)
        super().process_button_click(x, y, button)

    def process_key_press(self, keycode):
        # On X11 an internal popup can receive the grabbed media key directly.
        key = self.qtile.core.keysym_from_name
        if keycode in self.keys["left"] + self.keys["down"] or keycode == key("XF86AudioLowerVolume"):
            return self.audio.adjust(-audio.STEP)
        if keycode in self.keys["right"] + self.keys["up"] or keycode == key("XF86AudioRaiseVolume"):
            return self.audio.adjust(audio.STEP)
        if keycode in (ord("m"), ord(" "), key("XF86AudioMute")):
            return self.mute_or_retry()
        super().process_key_press(keycode)

    def finalize(self):
        if self.indicator.menu is self:
            self.indicator.menu = None
        super().finalize()
