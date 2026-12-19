"""Text and actions for qtile-extras popup grids."""

from html import escape
from math import pi

from qtile_extras.popup import PopupText

import theme
from components.icon import icon


def label(text, row, *, col=0, span=12, color=theme.TEXT, size=16, bold=False, **options):
    return PopupText(
        text, row=row, col=col, col_span=span,
        font=theme.SANS + (" Bold" if bold else ""),
        foreground=color, fontsize=size, **options,
    )


def button(text, row, on_click, *, color=theme.CYAN, fill=theme.SURFACE,
           align="center", **options):
    return label(
        text, row, color=color, background=fill, highlight=theme.FOCUS,
        highlight_radius=8, h_align=align, mouse_callbacks={"Button1": on_click}, **options,
    )


def header(title, close, *, symbol=None, color=theme.CYAN, span=10):
    prefix = icon(symbol, color, 18) + "   " if symbol else ""
    return [
        label(prefix + escape(title), 0, span=span, color=color, size=18, bold=True, markup=True),
        label("×", 0, col=11, span=1, size=22, color=theme.SUBTLE, h_align="center",
              highlight_method="text", highlight=theme.TEXT, mouse_callbacks={"Button1": close}),
    ]


def capsule(drawer, x, y, width, height, color):
    """Draw a pill, or a circle when width and height match."""
    ctx = drawer.ctx
    radius = height / 2
    drawer.set_source_rgb(color)
    ctx.new_sub_path()
    ctx.arc(x + width - radius, y + radius, radius, -pi / 2, pi / 2)
    ctx.arc(x + radius, y + radius, radius, pi / 2, 3 * pi / 2)
    ctx.close_path()
    ctx.fill()


class Toggle(PopupText):
    """Right-aligned switch with a read-only status beside it."""

    def __init__(self, on_click, **options):
        super().__init__(
            font=theme.SANS, fontsize=14, h_align="right", foreground=theme.SUBTLE,
            mouse_callbacks={"Button1": on_click}, can_focus=False, **options,
        )
        self.on = None
        self.pending = False

    def bind(self, text, on, *, enabled, pending):
        self.on = on
        self.pending = pending
        self.can_focus = enabled
        self.layout.width = self.width - (68 if on is not None else 8)
        self.text = text

    def mouse_in_control(self, x, y):
        # Leave a little padding around the track, excluding the status label.
        return (self.can_focus and x >= self.offsetx + self.width - 64
                and super().mouse_in_control(x, y))

    def paint(self):
        self.layout.draw(0, (self.height - self.layout.height) // 2)
        if self.on is None:
            return
        x, y = self.width - 56, (self.height - 26) // 2
        if self.can_focus and self._highlight:
            capsule(self.drawer, x - 3, y - 3, 54, 32, theme.FOCUS)
        track = theme.CYAN if self.on and self.can_focus else theme.DIM
        capsule(self.drawer, x, y, 48, 26, theme.YELLOW if self.pending else track)
        offset = 14 if self.pending else (25 if self.on else 3)
        capsule(self.drawer, x + offset, y + 3, 20, 20, theme.DESKTOP if self.on else theme.TEXT)
