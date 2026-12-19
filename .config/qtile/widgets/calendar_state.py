"""Date navigation and the visible range for the two calendar popups."""

from calendar import monthrange
from dataclasses import dataclass, replace
from datetime import date, timedelta

from services.agenda import DAY


@dataclass(frozen=True)
class CalendarState:
    today: date
    selected: date
    today_only: bool = False
    offset: int = 0

    @property
    def window(self):
        if self.today_only:
            return self.today, self.today + DAY
        first = self.selected.replace(day=1)
        last = first.replace(day=monthrange(first.year, first.month)[1])
        monday = first - timedelta(days=first.weekday())
        return monday, last + timedelta(days=7 - last.weekday())

    @property
    def days(self):
        if self.today_only:
            return ()
        start, until = self.window
        return tuple(start + i * DAY for i in range((until - start).days))

    def select(self, day):
        if self.today_only:
            return self
        return replace(self, selected=day, offset=0)

    def month(self, step):
        current = self.selected
        year, month = divmod(current.year * 12 + current.month - 1 + step, 12)
        if not 1 < year < 9999:
            return self
        day = min(current.day, monthrange(year, month + 1)[1])
        return self.select(date(year, month + 1, day))

    def rollover(self, today):
        if today == self.today:
            return self
        if self.today_only or self.selected == self.today:
            return replace(self, today=today, selected=today, offset=0)
        return replace(self, today=today)

    def scroll(self, step, count, page):
        end = max(0, count - page)
        return replace(self, offset=max(0, min(self.offset + step, end)))
