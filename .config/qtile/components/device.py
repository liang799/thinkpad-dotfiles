"""Shared clickable rows for wireless devices and networks."""

from libqtile import pangocffi
from qtile_extras.popup import PopupText

import theme
from components.button import capsule


SYMBOLS = {
    "audio-headphones": "", "audio-headset": "", "audio-card": "",
    "audio-speakers": "", "input-keyboard": "", "input-mouse": "󰍽",
    "input-gaming": "", "phone": "", "computer": "",
}


class ConnectionRow(PopupText):
    def __init__(self, row, activate):
        self.device = None
        super().__init__(
            row=row, col=0, col_span=12, font=theme.SANS + " Bold", fontsize=15,
            foreground=theme.TEXT, background=theme.SURFACE, highlight=theme.FOCUS,
            highlight_radius=10, can_focus=False,
            mouse_callbacks={"Button1": lambda: activate(self.device)},
        )

    def _configure(self, qtile, container):
        super()._configure(qtile, container)
        self.glyph = self.drawer.textlayout("", theme.CYAN, theme.ICONS, 17, None)
        self.detail = self.drawer.textlayout("", theme.SUBTLE, theme.SANS, 13, None, wrap=False)
        self.detail.layout.set_alignment(pangocffi.ALIGNMENTS["left"])
        self.action = self.drawer.textlayout("", theme.CYAN, theme.SANS + " Bold", 13, None)

    def display(self, item, glyph, detail, action, *, enabled, progress="", accent=theme.CYAN):
        self.device = item
        self.can_focus = enabled
        if not enabled:
            self.unfocus()
        self.glyph.text = glyph
        self.glyph.colour = theme.GREEN if item.connected else accent
        self.layout.text = item.name
        self.detail.text = detail
        self.detail.colour = theme.GREEN if item.connected else theme.SUBTLE
        self.action.text = progress or action
        self.action.colour = theme.YELLOW if progress else (
            theme.SUBTLE if item.connected or not enabled else accent
        )
        self.layout.width = self.width - self.action.width - 100
        self.detail.width = self.layout.width

    def paint(self):
        if not self.device:
            return
        self.clear(self._background)
        mid = self.height // 2
        capsule(self.drawer, 10, mid - 16, 32, 32, theme.FLOAT)
        self.glyph.draw(26 - self.glyph.width // 2, mid - self.glyph.height // 2)
        self.layout.draw(53, mid - self.layout.height)
        self.detail.draw(53, mid + 1)
        x = self.width - self.action.width - 22
        fill = theme.DESKTOP if self._highlight else theme.FLOAT
        capsule(self.drawer, x - 12, mid - 14, self.action.width + 24, 28, fill)
        self.action.draw(x, mid - self.action.height // 2)

    def finalize(self):
        if self.configured:
            for layout in (self.layout, self.glyph, self.detail, self.action):
                layout.finalize()


class DeviceRow(ConnectionRow):
    def bind(self, device, *, enabled, progress="", duplicate=False):
        if device.connected:
            detail = "Connected"
            if device.battery is not None:
                detail += f"   ·   {device.battery}% battery"
            action = "Disconnect"
        else:
            detail = "Paired" if device.paired else "Nearby"
            action = "Connect" if device.paired else "Pair & connect"
        if duplicate:
            suffix = device.path.rsplit("/dev_", 1)[-1].replace("_", "")[-4:]
            detail += f"   ·   {suffix}"
        self.display(device, SYMBOLS.get(device.icon, ""), detail, action,
                     enabled=enabled, progress=progress)
