"""The date opens a month navigator. The clock always opens today's agenda."""

import asyncio
from datetime import date, datetime

from libqtile.log_utils import logger

import theme
from components.button import button, header, label
from components.calendar import COLORS, WEEK_COLUMN, DayCell, EventRow
from components.menu import LiveMenu
from services import agenda
from widgets.calendar_state import CalendarState


class CalendarMenu(LiveMenu):
    interval = 30

    def __init__(self, qtile, today_only=False):
        today = date.today()
        self.state = CalendarState(today, today, today_only)
        self.agenda = None
        self.page = 5 if today_only else 3
        self.title, self.close = header("", self.kill, span=7 if today_only else 6)
        self.count = label("", 0, col=7, span=4, size=13, color=theme.SUBTLE, h_align="right")
        self.empty = label("", 1, size=15, color=theme.SUBTLE, h_align="center",
                           background=theme.SURFACE, highlight_radius=10)
        self.items = [EventRow(i + 1) for i in range(self.page)]
        self.previous = self.arrow("‹", 9, lambda: self.scroll(-self.page))
        self.next = self.arrow("›", 10, lambda: self.scroll(self.page))
        self.all_controls = [
            self.title, self.close, self.count, self.previous, self.next, self.empty, *self.items,
        ]
        if not today_only:
            self.title.fontsize = 21
            self.title.foreground = theme.YELLOW
            self.nav = [
                self.arrow("‹", 6, lambda: self.navigate(self.state.month(-1))),
                button("Today", 0, self.today, col=7, span=2, size=14, bold=True, color=theme.YELLOW),
                self.arrow("›", 9, lambda: self.navigate(self.state.month(1))),
            ]
            self.weekdays = [
                label(name, 1, col=i * WEEK_COLUMN, span=WEEK_COLUMN, h_align="center",
                      size=12, bold=True, color=theme.BLUE if i >= 5 else theme.SUBTLE)
                for i, name in enumerate(("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"))
            ]
            self.cells = [DayCell(i, self.select) for i in range(42)]
            self.day_title = label("", 8, span=7, size=16, markup=True, bold=True)
            self.all_controls.extend([*self.nav, *self.weekdays, *self.cells, self.day_title])
        super().__init__(qtile, 6 if today_only else 12, self.all_controls, width=450,
                         row_height=46, initial_focus=None)

    @staticmethod
    def arrow(text, col, action):
        return label(text, 0, col=col, span=1, size=23, color=theme.SUBTLE,
                     h_align="center", highlight=theme.FLOAT, highlight_radius=9,
                     mouse_callbacks={"Button1": action})

    def _configure(self, qtile=None):
        super()._configure(qtile)
        self.render()

    @property
    def events(self):
        return self.agenda.days.get(self.state.selected, ()) if self.agenda else ()

    async def refresh(self, action):
        self.navigate(self.state.rollover(date.today()))
        window = self.state.window
        try:
            result = await asyncio.to_thread(agenda.read, *window)
        except Exception:
            logger.exception("Unable to read calendar sources")
            result = agenda.Agenda({}, (), ("Calendars unavailable. Retrying…",))
        if not self.finalized and self.state.window == window:
            self.agenda = result
            self.state = self.state.scroll(0, len(self.events), self.page)
            self.render()

    def navigate(self, state):
        if state == self.state:
            return
        if state.window != self.state.window:
            self.agenda = None
            self.wake.set()
        self.state = state
        self.render()

    def today(self):
        self.select(date.today())
        self.wake.set()

    def select(self, day):
        self.navigate(self.state.select(day))

    def scroll(self, step):
        self.navigate(self.state.scroll(step, len(self.events), self.page))

    def process_button_click(self, x, y, button):
        if button in (4, 5):
            step = -1 if button == 4 else 1
            if self.state.today_only or y >= self.day_title.offsety:
                self.scroll(step)
            else:
                self.navigate(self.state.month(step))
        else:
            super().process_button_click(x, y, button)

    def process_key_press(self, keycode):
        key = self.qtile.core.keysym_from_name
        if keycode in (key("Page_Up"), key("Page_Down")):
            step = -1 if keycode == key("Page_Up") else 1
            return self.scroll(step * self.page)
        if self.state.today_only:
            if keycode in self.keys["up"] + self.keys["down"]:
                return self.scroll(-1 if keycode in self.keys["up"] else 1)
        else:
            if keycode in (key("Home"), ord("t")):
                return self.today()
            for direction, step in (("left", -1), ("right", 1), ("up", -7), ("down", 7)):
                if keycode in self.keys[direction]:
                    return self.select(self.state.selected + step * agenda.DAY)
        super().process_key_press(keycode)

    def position(self, control, row):
        control.offsety = self.title.offsety + round(row * self.row_height)
        self.controls.append(control)

    def accent(self, event):
        return self.colors.get(event.source, theme.CYAN)

    def show_month(self):
        state = self.state
        self.title.text = (f'<b>{state.selected:%B}</b>  '
                           f'<span foreground="{theme.SUBTLE}">{state.selected.year}</span>')
        self.controls.extend([*self.nav, *self.weekdays])
        days = state.days
        for cell, day in zip(self.cells, days):
            events = self.agenda.days.get(day, ()) if self.agenda else ()
            cell.bind(day, state, [self.accent(event) for event in events[:3]])
            self.controls.append(cell)
        row = 2 + len(days) // 7
        self.position(self.day_title, row)
        title = "Today" if state.selected == state.today else state.selected.strftime("%A")
        self.day_title.text = f'{title}  <span foreground="{theme.SUBTLE}">·  {state.selected:%b} {state.selected.day}</span>'
        return row

    def render(self):
        state = self.state
        sources = self.agenda.sources if self.agenda else ()
        self.colors = {source: COLORS[i % len(COLORS)] for i, source in enumerate(sources)}
        self.controls = [self.title, self.close]
        if state.today_only:
            self.title.text = (f'<span foreground="{theme.GREEN}">Today</span>   '
                               f'<span foreground="{theme.SUBTLE}" size="small">'
                               f'{state.today:%a, %b} {state.today.day}</span>')
            row = 0
        else:
            row = self.show_month()

        count = len(self.events)
        if count:
            self.position(self.count, row)
            edge = self.previous if count > self.page else self.close
            self.count.width = self.count.layout.width = edge.offsetx - self.count.offsetx - 6
            if count > self.page:
                self.count.text = f"{state.offset + 1}–{state.offset + self.page} / {count}"
                for arrow, enabled in ((self.previous, state.offset > 0),
                                       (self.next, state.offset + self.page < count)):
                    arrow.foreground = theme.SUBTLE if enabled else theme.DIM
                    arrow.can_focus = enabled
                    self.position(arrow, row)
            else:
                self.count.text = f"{count} event" if count == 1 else f"{count} events"

        now = datetime.now()
        row += 1
        for item, event in zip(self.items, self.events[state.offset:state.offset + self.page]):
            self.position(item, row)
            item.bind(event, state.selected, self.accent(event), now)
            row += 1

        if not count or (not state.today_only and self.agenda.warnings):
            self.position(self.empty, row)
            self.empty.foreground = theme.SUBTLE
            if self.agenda is None:
                self.empty.text = "Loading events…"
            elif self.agenda.warnings:
                self.empty.foreground = theme.YELLOW
                self.empty.text = ("Couldn’t load all of today’s events"
                                   if state.today_only else self.agenda.warnings[0])
            else:
                self.empty.text = "No events today" if state.selected == state.today else "No events scheduled"
            row += 1

        self.focusable_controls = [c for c in self.controls if c.can_focus]
        if self._focused and self._focused not in self.focusable_controls:
            self._focused.unfocus()
            self._focused = None
        height = round(2 * self.margin + row * self.row_height)
        if height != self.popup.height:
            self.popup.height = height
            self.popup.place()
        self.draw()
        if self.qtile.core.name == "x11":
            self.qtile.core.flush()

    def finalize(self):
        self.controls = self.all_controls
        super().finalize()
