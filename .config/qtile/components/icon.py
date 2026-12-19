"""Symbolic icons for the Genome bar and menus."""

from pathlib import Path

from qtile_extras.images import ImgMask
from qtile_extras.widget.decorations import RectDecoration

import theme

ADWAITA = Path("/usr/share/icons/Adwaita/symbolic")
WORKSPACES = (
    "legacy/web-browser", "status/mail-unread", "mimetypes/audio-x-generic",
    "devices/computer", "legacy/utilities-terminal", "actions/chat-message-new",
    "devices/camera-video", "places/folder", "categories/preferences-system",
)


def workspace_icon(box):
    """Let GroupBox2 determine the active colour and qtile-extras tint the SVG."""
    if not hasattr(box, "symbol"):
        name = WORKSPACES[box.index]
        path = ADWAITA / f"{name}-symbolic.svg"
        if not path.exists():
            path = theme.ASSETS / "icons" / f"{Path(name).name}.png"
        box.symbol = ImgMask.from_path(str(path))
        box.symbol.resize(height=18)
        box.symbol.attach_drawer(box.drawer)
    box.symbol.draw(
        (box.size - box.symbol.width) // 2,
        (box.bar.height - box.symbol.height) // 2,
        box.text_colour,
    )


def icon(symbol, color, size=17):
    return f'<span font_desc="{theme.ICONS} {size}px" foreground="{color}">{symbol}</span>'


def pill():
    return [
        RectDecoration(
            colour=theme.SURFACE, filled=True, radius=13, padding_y=7, padding_x=5,
        )
    ]
