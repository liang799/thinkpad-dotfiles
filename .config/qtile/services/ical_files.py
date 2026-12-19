"""Read iCalendar exports and local CalDAV mirrors, without network access."""

import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from services.agenda import DAY, Event

try:
    import recurring_ical_events
    from icalendar import Calendar
except ImportError:
    Calendar = None


def read_file(path, source, first, until, warnings):
    data = path.read_bytes()
    if Calendar is None:
        yield from simple_events(data.decode("utf-8-sig"), source, warnings)
        return

    calendar = Calendar.from_ical(data)
    source = str(calendar.get("X-WR-CALNAME") or source)
    # Pad the query for zones either side of local midnight. The agenda clips it.
    for item in recurring_ical_events.of(calendar).between(first - DAY, until + DAY):
        if str(item.get("STATUS", "")).upper() == "CANCELLED":
            continue
        start = item.decoded("DTSTART")
        end = item.decoded("DTEND") if "DTEND" in item else None
        if end is None and "DURATION" in item:
            end = start + item.decoded("DURATION")
        yield Event.make(item.get("SUMMARY"), start, end, source, item.get("LOCATION"), item.get("UID"))


def timestamp(field):
    params, value = field
    if "T" not in value:
        return date.fromisoformat(value)
    result = datetime.fromisoformat(value)
    zone = re.search(r'(?:^|;)TZID="?([^";]+)', params, re.I)
    if zone and result.tzinfo is None:
        result = result.replace(tzinfo=ZoneInfo(zone[1]))
    return result


def duration(value):
    match = re.fullmatch(r"[+]?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value)
    if not match:
        raise ValueError("Invalid duration")
    weeks, days, hours, minutes, seconds = map(int, match.groups("0"))
    return timedelta(weeks=weeks, days=days, hours=hours, minutes=minutes, seconds=seconds)


def simple_events(text, source, warnings):
    """Read single events when the optional recurrence library isn't installed."""
    fields = None
    nested = 0
    for line in re.sub(r"\r?\n[ \t]", "", text).splitlines():
        key, _, value = line.partition(":")
        name, _, params = key.partition(";")
        name = name.upper()
        if name == "BEGIN" and value == "VEVENT":
            fields = {}
            nested = 0
        elif fields is None:
            continue
        elif name == "BEGIN":
            nested += 1
        elif nested:
            if name == "END":
                nested -= 1
        elif name == "END" and value == "VEVENT":
            try:
                if fields.get("STATUS") == "CANCELLED":
                    continue
                if "RRULE" in fields or "RDATE" in fields:
                    warnings.append("Repeating events need recurrence support.")
                    continue
                start = timestamp(fields["DTSTART"])
                end = timestamp(fields["DTEND"]) if "DTEND" in fields else None
                if end is None and "DURATION" in fields:
                    end = start + duration(fields["DURATION"])
                yield Event.make(fields.get("SUMMARY"), start, end, source,
                                 fields.get("LOCATION"), fields.get("UID"))
            except (KeyError, ValueError, OverflowError):
                warnings.append("Some events could not be read.")
            finally:
                fields = None
        elif name in ("DTSTART", "DTEND"):
            fields[name] = params, value
        elif name in ("UID", "STATUS", "SUMMARY", "LOCATION", "DURATION", "RRULE", "RDATE"):
            fields[name] = re.sub(r"\\([nN,;\\])", lambda m: " " if m[1] in "nN" else m[1], value)
