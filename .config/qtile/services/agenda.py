"""Read the visible calendar range in local wall time. End dates are exclusive."""

import os
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
CALENDARS = DATA / "calendars"
DAY = timedelta(days=1)


def midnight(day):
    return datetime.combine(day, time.min)


def local(value):
    if not isinstance(value, datetime):
        return midnight(value)
    if value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


def clean(text):
    return " ".join(str(text or "").split())


@dataclass(frozen=True)
class Event:
    title: str
    start: datetime
    end: datetime
    source: str
    all_day: bool = False
    location: str = ""
    uid: str = ""

    @classmethod
    def make(cls, title, start, end, source, location="", uid=""):
        all_day = not isinstance(start, datetime)
        start = local(start)
        finish = local(end) if end else start
        if all_day and finish <= start:
            finish = start + DAY
        return cls(clean(title) or "Untitled event", start, finish, clean(source),
                   all_day, clean(location), str(uid or ""))

    @property
    def last_day(self):
        return max(self.start, self.end - timedelta(microseconds=1)).date()


@dataclass(frozen=True)
class Agenda:
    days: dict[date, tuple[Event, ...]]
    sources: tuple[str, ...]
    warnings: tuple[str, ...] = ()


def group(events, first, until, sources, warnings=()):
    days = {}
    seen = set()
    for event in sorted(events, key=lambda e: (not e.all_day, e.start, e.title.casefold())):
        key = (event.uid, event.start) if event.uid else event
        if key in seen:
            continue
        seen.add(key)
        day = max(first, event.start.date())
        while day < until and day <= event.last_day:
            days.setdefault(day, []).append(event)
            day += DAY
    names = dict.fromkeys(sources)
    names.update((event.source, None) for items in days.values() for event in items)
    return Agenda({d: tuple(items) for d, items in days.items()},
                  tuple(names), tuple(dict.fromkeys(warnings)))


def read(first, until):
    # Both providers run in a worker. A broken source must not hide the others.
    from services.ical_files import read_file
    from services.system_calendar import read_system

    events, sources, warnings = [], [], []
    try:
        read_system(first, until, events, sources, warnings)
    except (AttributeError, TypeError, RuntimeError, ValueError, OSError, OverflowError):
        warnings.append("System calendars unavailable.")
    try:
        for path in sorted(CALENDARS.rglob("*.ics")):
            if not path.is_file():
                continue
            source = "Local" if path.parent == CALENDARS else path.parent.name
            sources.append(source)
            try:
                events.extend(read_file(path, source, first, until, warnings))
            except Exception:
                # Parser and timezone errors in one export should stay local to it.
                warnings.append("Some calendar files could not be read.")
    except OSError:
        warnings.append("Calendar folder unavailable.")
    return group(events, first, until, sources or ["Local"], warnings)
