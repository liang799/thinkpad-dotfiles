"""Assemble the bar and preserve the genome-panel dashboard's Qtile commands."""

from functools import partial
from html import escape

from libqtile import bar, pangocffi
from libqtile.command.base import expose_command
from libqtile.lazy import lazy
from qtile_extras import widget
from qtile_extras.widget.groupbox2 import GroupBoxRule

import theme
from components.icon import icon, pill, workspace_icon
from services import battery, bluetooth, network
from services.commands import PANEL
from widgets.agenda import CalendarMenu
from widgets.battery import BatteryMenu, battery_label
from widgets.bluetooth import BluetoothMenu
from widgets.power_menu import Confirmation, PowerMenu
from widgets.volume import VolumeIndicator, VolumeMenu
from widgets.wifi import WifiMenu


class Genome(widget.TextBox):
    """Dashboard launcher and single owner of the currently open popup."""

    menu = None
    kind = None

    def __init__(self):
        super().__init__(
            "󰚄", name="genome", font=theme.ICONS, foreground=theme.BLUE, fontsize=27, padding=12,
            mouse_callbacks={"Button1": lazy.spawn([PANEL, "dashboard"])},
        )

    @expose_command()
    def close_menu(self):
        if self.menu and not self.menu.finalized:
            self.menu.kill()
        self.menu = self.kind = None

    @expose_command()
    def toggle_status(self, kind):
        menus = {
            "battery": BatteryMenu,
            "volume": VolumeMenu,
            "bluetooth": BluetoothMenu,
            "network": WifiMenu,
            "clock": partial(CalendarMenu, today_only=True),
            "date": CalendarMenu,
            "session": partial(PowerMenu, confirm=self.confirm),
        }
        if kind not in menus:
            return
        same = self.kind == kind and not self.menu.finalized
        self.close_menu()
        if same:
            return

        self.menu = menus[kind](self.qtile)
        self.kind = kind
        anchor = self.qtile.widgets_map.get(kind)
        center = anchor.offsetx + anchor.width // 2 if anchor else self.bar.width
        x = max(8, min(center - self.menu.width // 2, self.bar.width - self.menu.width - 10))
        self.menu.show(x=x, y=self.bar.height + 7)

    def confirm(self, action):
        self.close_menu()
        self.menu = Confirmation(self.qtile, action)
        self.menu.show(centered=True)

    @expose_command()
    def confirm_logout(self):
        self.confirm("logout")

    def finalize(self):
        self.close_menu()
        super().finalize()


def workspaces():
    return widget.GroupBox2(
        decorations=pill(), visible_groups=list("123456789"),
        rules=[
            GroupBoxRule(text_colour=theme.CYAN).when(focused=True),
            GroupBoxRule(text_colour=theme.TEXT).when(occupied=True),
            GroupBoxRule(box_size=38).when(
                func=lambda rule, box: box.bar.width >= 2000 or box.index in (0, 8)
            ),
            GroupBoxRule(text_colour=theme.DIM, text="", box_size=29, custom_draw=workspace_icon),
        ],
    )


class WindowTitle(widget.WindowName):
    def draw(self):
        self.layout.width = max(0, self.width - 2 * self.padding)
        self.layout.layout.set_ellipsize(pangocffi.ELLIPSIZE_END)
        super().draw()


class Terminal(widget.TextBox):
    @property
    def formatted_text(self):
        return self.text if self.bar.width >= 1280 else icon("", theme.ORANGE)


class Connection(widget.GenPollText):
    """Collapse long connection labels on narrow outputs, keeping both menus."""

    @property
    def formatted_text(self):
        if self.bar.width < 1280:
            return self.fmt.format("").strip()
        return super().formatted_text


class Calendar(widget.Clock):
    @property
    def formatted_text(self):
        if self.bar.width < 1785:
            return icon("", theme.YELLOW)
        return super().formatted_text


def indicator(kind, symbol=None, color=None, **options):
    return dict(
        name=kind, fmt=icon(symbol, color) + " {}" if symbol else "{}", markup=True,
        padding=18, decorations=pill(),
        mouse_callbacks={"Button1": lazy.widget["genome"].toggle_status(kind), **options},
    )


def top_bar(terminal):
    battery_level = battery.BatteryLevel()
    widgets = [
        Genome(),
        workspaces(),
        widget.TextBox(
            icon("", theme.CYAN), padding=21, decorations=pill(),
            mouse_callbacks={"Button1": lazy.spawn([PANEL, "history"])},
        ),
        Terminal(
            icon("", theme.ORANGE) + "  Terminal", foreground=theme.ORANGE,
            padding=25, decorations=pill(), mouse_callbacks={"Button1": lazy.spawn(terminal)},
        ),
        WindowTitle(
            name="windowname", foreground=theme.TEAL, empty_group_string="Qtile", format="▣  {name}",
            parse_text=lambda title: " ".join((title or "Qtile").split()),
            mouse_callbacks={"Button1": lazy.widget["genome"].close_menu()},
        ),
        widget.Prompt(),
        widget.GenPollText(
            func=partial(battery_label, battery_level), update_interval=2, **indicator("battery"),
        ),
        VolumeIndicator(terminal, **indicator("volume")),
        Connection(
            func=bluetooth.label, update_interval=12,
            **indicator("bluetooth", "", theme.CYAN),
        ),
        Connection(
            func=lambda: escape(network.label()), update_interval=12,
            **indicator("network", "", theme.PURPLE),
        ),
        Calendar(
            format="%a, %b %d", update_interval=60,
            **indicator("date", "", theme.YELLOW),
        ),
        widget.Clock(
            format="%I:%M %p", update_interval=60,
            **indicator("clock", "", theme.GREEN),
        ),
        widget.TextBox(
            icon("", theme.BLUE), name="session", padding=15,
            mouse_callbacks={"Button1": lazy.widget["genome"].toggle_status("session")},
        ),
    ]
    return bar.Bar(widgets, theme.BAR_HEIGHT, background=theme.BACKGROUND)
