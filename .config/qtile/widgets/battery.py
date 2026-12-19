import asyncio
from functools import partial

from dbus_fast.errors import DBusFastError
from qtile_extras.popup import PopupSlider

import theme
from components.button import button, header, label
from components.icon import icon
from components.menu import LiveMenu
from services import battery


PLAN_ICONS = {
    "power-saver": ("", theme.GREEN),
    "balanced": ("", theme.CYAN),
    "performance": ("", theme.YELLOW),
}


def battery_label(read_level):
    text = read_level()
    if text == "—":
        return icon("󰂑", theme.DIM) + " —"
    level = int(text.rstrip("%"))
    symbols = "󰂎󰁺󰁻󰁼󰁽󰁾󰁿󰂀󰂁󰂂󰁹"
    symbol = symbols[min(10, (level + 5) // 10)]
    return icon(symbol, theme.RED if level <= 15 else theme.GREEN, 19) + " " + text


class BatteryMenu(LiveMenu):
    interval = 3

    def __init__(self, qtile):
        self.active = None
        self.available = set()
        self.gauge = PopupSlider(
            name="charge", row=1, col_span=12, max_value=100, marker_size=0,
            bar_size=7, colour_below=theme.GREEN, colour_above=theme.BORDER,
        )
        self.percent = label("—", 0, col=7, span=3, name="level", h_align="right", bold=True, size=18)
        self.plans = {
            key: button(name, row, partial(self.select, key), name=key, color=theme.SUBTLE,
                        align="left", markup=True)
            for row, (key, name) in enumerate(battery.PLANS.items(), 4)
        }
        controls = [
            *header("Battery", self.kill, span=7),
            self.percent,
            self.gauge,
            label("", 2, name="reading", size=15),
            label("Reading power plans…", 3, name="notice", color=theme.CYAN, bold=True),
            *self.plans.values(),
        ]
        super().__init__(qtile, 7, controls, row_height=40)

    def select(self, key):
        if key in self.available and key != self.active and not self.pending:
            self.update_controls(notice="Switching…")
            self.request(key)

    async def refresh(self, action):
        level, detail = await asyncio.to_thread(battery.details)
        self.gauge.colour_below = theme.RED if level is not None and level <= 15 else theme.GREEN
        self.percent.foreground = self.gauge.colour_below
        percent = f"{level}%" if level is not None else "—"
        self.update_controls(charge=level or 0, reading=detail, level=percent)
        notice = "Power plan"
        degraded = ""
        try:
            self.active, self.available, degraded = await asyncio.wait_for(battery.profiles(action), 5)
            if action and self.active != action:
                notice = "Plan did not change"
        except (DBusFastError, OSError, RuntimeError, TimeoutError, EOFError, KeyError):
            notice = "Could not switch plans" if action else "Plans unavailable"
            if not action:
                self.active = None
                self.available.clear()

        plans = {}
        for key, name in battery.PLANS.items():
            if key not in self.available:
                name += "   ·   Unavailable"
            elif key == "performance" and degraded:
                reason = {"lap-detected": "Limited on lap", "high-operating-temperature": "Heat limit"}
                name += "   ·   " + reason.get(degraded, "Limited")
            symbol, color = PLAN_ICONS[key]
            selected = key == self.active
            if key not in self.available:
                color = theme.DIM
            control = self.plans[key]
            control.foreground = theme.TEXT if key in self.available else theme.DIM
            control.background = theme.FLOAT if selected else theme.SURFACE
            if selected:
                name = f'<b>{name}</b>    <span foreground="{color}">✓</span>'
            plans[key] = f"   {icon(symbol, color, 18)}    {name}"
        self.update_controls(notice=notice, **plans)
