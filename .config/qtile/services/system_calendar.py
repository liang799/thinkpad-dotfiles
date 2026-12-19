"""Optional GNOME Calendar / Evolution Data Server reader."""

from datetime import date, datetime
from pathlib import Path

from services.agenda import Event, midnight


def local_time(value):
    day = date(value.get_year(), value.get_month(), value.get_day())
    if value.is_date():
        return day
    zone = value.get_timezone()
    if zone:
        return datetime.fromtimestamp(value.as_timet_with_zone(zone))
    return datetime.combine(day, datetime.min.time()).replace(
        hour=value.get_hour(), minute=value.get_minute(), second=value.get_second(),
    )


def read_system(first, until, events, sources, warnings):
    try:
        import gi
        gi.require_version("EDataServer", "1.2")
        gi.require_version("ECal", "2.0")
        from gi.repository import ECal, EDataServer, GLib, ICalGLib
    except (ImportError, ValueError):
        return  # A standalone Qtile installation may have no desktop calendar.

    try:
        registry = EDataServer.SourceRegistry.new_sync(None)
        extension = EDataServer.SOURCE_EXTENSION_CALENDAR
        calendars = registry.list_enabled(extension)
    except GLib.Error:
        warnings.append("System calendars unavailable.")
        return

    start = int(midnight(first).timestamp())
    end = int(midnight(until).timestamp())
    zone = GLib.TimeZone.new_local().get_identifier()
    if not zone or zone.startswith((":", "/")) or zone == "localtime":
        zone = str(Path("/etc/localtime").resolve()).partition("zoneinfo/")[2]
    timezone = ICalGLib.Timezone.get_builtin_timezone(zone) if zone else None
    for source in calendars:
        if not source.get_extension(extension).get_selected():
            continue
        name = source.get_display_name()
        sources.append(name)

        def collect(component, begin, finish, *_):
            if component.get_status() != ICalGLib.PropertyStatus.CANCELLED:
                events.append(Event.make(
                    component.get_summary(), local_time(begin), local_time(finish), name,
                    component.get_location(), component.get_uid(),
                ))
            return True

        try:
            client = ECal.Client.connect_sync(source, ECal.ClientSourceType.EVENTS, 3, None)
            if timezone:
                client.set_default_timezone(timezone)
            client.generate_instances_sync(start, end, None, collect)
        except (GLib.Error, TypeError, ValueError):
            warnings.append("Some system calendars could not be read.")
