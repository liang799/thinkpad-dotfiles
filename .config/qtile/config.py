"""Qtile window management, shortcuts and screen setup."""

import sys
from pathlib import Path

from libqtile import layout, qtile
from libqtile.config import Click, Drag, Group, Key, Match, Screen
from libqtile.lazy import lazy

import theme
from services import audio, power
from services.commands import BIN, LAPTOP, PANEL

# Prefer the installed package. This machine also has an offline copy.
extras = str(Path.home() / ".local/share/qtile/qtile-extras-0.37.1")
if extras not in sys.path:
    sys.path.append(extras)

from widgets.panel import top_bar

mod = "mod4"
terminal = "alacritty"
# SDDM sets en_US.UTF-8, which isn't generated on this machine.
launcher = ["env", "LC_ALL=C.UTF-8", "rofi", "-show", "drun"]
groups = [Group(name) for name in "123456789"]

keys = [
    # Launchers and desktop controls
    Key([mod], "Return", lazy.spawn(terminal), desc="Launch terminal"),
    Key([mod], "d", lazy.spawn(launcher), desc="Applications"),
    Key([mod], "space", lazy.spawn(launcher), desc="Applications (Spotlight)"),
    Key([mod], "b", lazy.spawn("firefox"), desc="Browser"),
    Key([mod], "a", lazy.spawn(f"{terminal} -e wiremix"), desc="Audio mixer"),
    Key([mod], "m", lazy.spawn(f"{terminal} -e btop"), desc="System monitor"),
    Key([mod, "shift"], "n", lazy.spawn(f"{terminal} -e nmtui"), desc="Network settings"),
    Key([mod], "r", lazy.spawncmd(), desc="Command prompt"),
    Key([mod], "g", lazy.spawn([PANEL, "dashboard"]), desc="Genome dashboard"),
    Key([mod], "n", lazy.spawn([PANEL, "history"]), desc="Notification history"),
    Key([mod], "i", lazy.spawn(str(BIN / "night-light")), desc="Pause or resume night light"),
    Key([mod], "p", lazy.spawn([LAPTOP, "power"]), desc="Toggle battery saver"),
    Key([mod, "shift"], "x", lazy.spawn(power.LOCK), desc="Lock session"),
    Key([mod, "control"], "r", lazy.reload_config(), desc="Reload Qtile"),
    Key([mod, "control"], "q", lazy.widget["genome"].confirm_logout(), desc="Confirm logout"),
    # Hardware keys
    Key([], "XF86MonBrightnessUp", lazy.spawn([LAPTOP, "5"]), desc="Brightness up"),
    Key([], "XF86MonBrightnessDown", lazy.spawn([LAPTOP, "-5"]), desc="Brightness down"),
    Key([], "XF86AudioRaiseVolume", lazy.widget["volume"].adjust(audio.STEP), desc="Volume up"),
    Key([], "XF86AudioLowerVolume", lazy.widget["volume"].adjust(-audio.STEP), desc="Volume down"),
    Key([], "XF86AudioMute", lazy.widget["volume"].toggle_mute(), desc="Mute speakers"),
    Key([], "XF86AudioMicMute", lazy.spawn(audio.MIC_MUTE), desc="Mute microphone"),
    # Windows and layouts
    Key([mod], "Tab", lazy.next_layout(), desc="Switch layout"),
    Key([mod], "q", lazy.window.kill(), desc="Close window"),
    Key([mod], "f", lazy.window.toggle_fullscreen(), desc="Toggle fullscreen"),
    Key([mod], "t", lazy.window.toggle_floating(), desc="Toggle floating"),
    Key([mod, "control"], "n", lazy.layout.normalize(), desc="Reset window sizes"),
    Key([mod, "shift"], "Return", lazy.layout.toggle_split(), desc="Toggle split"),
]

for key, direction in {"h": "left", "l": "right", "j": "down", "k": "up"}.items():
    keys.extend([
        Key([mod], key, getattr(lazy.layout, direction)(), desc=f"Focus {direction}"),
        Key([mod, "shift"], key, getattr(lazy.layout, f"shuffle_{direction}")(), desc=f"Move {direction}"),
        Key([mod, "control"], key, getattr(lazy.layout, f"grow_{direction}")(), desc=f"Grow {direction}"),
    ])

for group in groups:
    name = group.name
    keys.extend([
        Key([mod], name, lazy.group[name].toscreen(), desc=f"Switch to group {name}"),
        Key([mod, "shift"], name, lazy.window.togroup(name, switch_group=True),
            desc=f"Move window to group {name} and follow"),
    ])

for vt in range(1, 8):
    keys.append(Key(
        ["control", "mod1"], f"f{vt}",
        lazy.core.change_vt(vt).when(func=lambda: qtile.core.name == "wayland"),
        desc=f"Switch to VT{vt}",
    ))

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

layouts = [
    layout.Columns(
        border_focus_stack=[theme.CYAN, theme.BLUE],
        border_focus=theme.FOCUS, border_normal=theme.BORDER, border_width=2, margin=8,
    ),
    layout.Max(),
]
floating_layout = layout.Floating(
    border_width=2, border_focus=theme.FOCUS, border_normal=theme.FLOAT,
    float_rules=[
        *layout.Floating.default_float_rules,
        *(Match(wm_class=name) for name in ("confirmreset", "makebranch", "maketag", "ssh-askpass")),
        Match(title="branchdialog"),
        Match(title="pinentry"),
    ],
)

widget_defaults = dict(font=theme.MONO, fontsize=15, padding=9, foreground=theme.TEXT)
extension_defaults = widget_defaults.copy()
wmname = "LG3D"


screens = [
    Screen(
        wallpaper=str(theme.ASSETS / "desktop.png"),
        wallpaper_mode="fill",
        background=theme.DESKTOP,
        top=top_bar(terminal),
    )
]
