"""Calendar cells and agenda cards for Qtile's popup grid."""

from libqtile import pangocffi
from qtile_extras.popup import PopupText

import theme
from components.button import capsule

WEEK_COLUMN = 12 / 7
COLORS = (theme.CYAN, theme.PURPLE, theme.GREEN, theme.ORANGE, theme.BLUE)


def clock(value):
    return value.strftime("%I:%M %p").lstrip("0")


class DayCell(PopupText):
    def __init__(self, index, select):
        self.day = None
        super().__init__(
            row=2 + index // 7, col=(index % 7) * WEEK_COLUMN, col_span=WEEK_COLUMN,
            font=theme.SANS + " Bold", fontsize=15, h_align="center", highlight=theme.FLOAT,
            mouse_callbacks={"Button1": lambda: select(self.day)},
        )

    def bind(self, day, state, dots):
        self.day = day
        self.today = day == state.today
        self.selected = day == state.selected
        self.in_month = day.month == state.selected.month
        self.dots = dots
        self.layout.text = str(day.day)

    def paint(self):
        if self.day is None:
            return
        x, mid = self.width // 2, self.height // 2
        ink = theme.TEXT if self.in_month else theme.DIM
        if self.selected:
            capsule(self.drawer, x - 18, mid - 18, 36, 36, theme.YELLOW)
            ink = theme.DESKTOP
        elif self.today or self._highlight:
            if self.today:
                capsule(self.drawer, x - 18, mid - 18, 36, 36, theme.YELLOW)
                ink = theme.YELLOW
            fill = theme.FOCUS if self._highlight else theme.BACKGROUND
            capsule(self.drawer, x - 16, mid - 16, 32, 32, fill)
        self.layout.colour = ink
        self.layout.draw(0, mid - self.layout.height // 2 - 1)
        for i, color in enumerate(self.dots):
            left = x + (i - (len(self.dots) - 1) / 2) * 6 - 2
            capsule(self.drawer, left, mid + 9, 4, 4, theme.DESKTOP if self.selected else color)


class EventRow(PopupText):
    def __init__(self, row):
        super().__init__(row=row, col=0, col_span=12, background=theme.SURFACE, foreground=theme.TEXT,
                         highlight_radius=10, font=theme.SANS + " Bold", fontsize=15)

    def _configure(self, qtile, container):
        super()._configure(qtile, container)
        self.layout.width = self.width - 117
        self.detail = self.drawer.textlayout("", theme.SUBTLE, theme.SANS, 13, None, wrap=False)
        self.detail.layout.set_alignment(pangocffi.ALIGNMENTS["left"])
        self.detail.width = self.layout.width
        self.start = self.drawer.textlayout("", theme.TEXT, theme.SANS + " Bold", 13, None)
        self.end = self.drawer.textlayout("", theme.SUBTLE, theme.SANS, 12, None)

    def bind(self, event, day, accent, now):
        self.accent = accent
        self.layout.text = event.title
        self.detail.text = "   ·   ".join(filter(None, (event.location, event.source)))
        ongoing = not event.all_day and event.start <= now < event.end and day == now.date()
        self.start.colour = theme.GREEN if ongoing else theme.TEXT
        if event.all_day:
            self.start.text, self.end.text = "All day", ""
        else:
            self.start.text = "Earlier" if event.start.date() < day else clock(event.start)
            if event.last_day > day:
                end = "Continues"
            elif event.end.date() > day:
                end = "Midnight"
            else:
                end = clock(event.end)
            self.end.text = end if event.end > event.start else ""

    def paint(self):
        self.clear(self.background)
        mid = self.height // 2
        self.start.draw(44 - self.start.width // 2, mid - (16 if self.end.text else 8))
        if self.end.text:
            self.end.draw(44 - self.end.width // 2, mid + 1)
        self.drawer.set_source_rgb(self.accent)
        self.drawer.ctx.rectangle(87, mid - 13, 3, 26)
        self.drawer.ctx.fill()
        self.layout.draw(103, mid - self.layout.height)
        self.detail.draw(103, mid)

    def finalize(self):
        if self.configured:
            for layout in (self.layout, self.detail, self.start, self.end):
                layout.finalize()
