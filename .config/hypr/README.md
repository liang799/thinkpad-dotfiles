# Hyprland and Caelestia

Start with [hyprland.lua](hyprland.lua), the equivalent of Qtile’s `config.py`.
Hyprland handles keys, windows and screens. Caelestia draws the bar, launcher and dashboard.

## What do you want to change?

| Change | Where to edit |
| --- | --- |
| Apps and keys | [hyprland.lua](hyprland.lua) → Applications and Shortcuts |
| Tiling, workspaces, touchpad or screen scale | [hyprland.lua](hyprland.lua) → the matching section. The laptop panel uses `scale = 1.5`. |
| Window colours, gaps, borders, blur or shadows | [theme.lua](theme.lua) |
| Animation speeds and curves | [animations.lua](animations.lua) |
| Bar widgets and their order | [caelestia/shell.json](caelestia/shell.json) → `bar.entries` |
| Fonts, desktop clock or outer border | Same file → `appearance.font`, `background.desktopClock` or `border` |
| Weather, time format or volume steps | Same file → `services` |
| Apps launched from Caelestia | Same file → `general.apps`. Update this too when changing the terminal. |
| Super+C clock popup | [widgets/ClockPopup.qml](widgets/ClockPopup.qml) → `clockScale` and timer `interval` |
| Login programs or environment variables | [services/startup.lua](services/startup.lua) |
| Lid, dock and wake handling | [services/displays.lua](services/displays.lua) |
| Idle timeouts, lock screen or night light | [hypridle.conf](hypridle.conf), [hyprlock.conf](hyprlock.conf) or [hyprsunset.conf](hyprsunset.conf) |

## Everyday edits

**Add an app shortcut.** Put a line like this under Shortcuts in `hyprland.lua`.
Use `run` for a command and `bind` for a Hyprland action. The last string describes the shortcut in `hyprctl binds`.

```lua
run("SUPER + E", "firefox", "Open browser")
```

**Show the clock on the bar.** In `bar.entries`, change the `clock` entry’s `enabled` to `true`.
The desktop clock in the top right has its own switch. Likewise, `bar.workspaces.shown` controls the five visible indicators. The number keys in `hyprland.lua` still reach ten workspaces.

**Check the time.** Super+C shows the time and date for three seconds on the focused screen.
Press it again to extend the display. The shortcut in `hyprland.lua` calls `caelestia:clock`.
[ClockPopup.qml](widgets/ClockPopup.qml) reuses Caelestia’s desktop clock, including its font, palette and time format.
The local [shell.qml](../quickshell/caelestia/shell.qml) loads this widget alongside the packaged shell via the `CaelestiaShell.qml` link.

**Change the widget design.** The files in `widgets/` link to the custom components in `~/.config/quickshell/caelestia/`.
[ActiveWindow.qml](widgets/ActiveWindow.qml) draws the title and pulsing dot.
[Workspace.qml](widgets/Workspace.qml) draws one indicator.
[Workspaces.qml](widgets/Workspaces.qml) arranges the indicators and tracks monitor changes.
[ContentWindow.qml](widgets/ContentWindow.qml) follows the current monitor when docking or undocking.
It expands the edge gesture area only on an empty workspace, so the drawer leaves app controls clickable while displays reconnect.

The [caelestia](caelestia/) folder links to `~/.config/caelestia/`. Its settings UI may reformat JSON on save.
[cli.json](caelestia/cli.json) controls which other apps Caelestia themes.
The [session](session) script starts the shell and handles locking and power confirmations.
Edit the [confirmation template](caelestia/templates/confirm.rasi) to style the prompt. Caelestia generates `confirm.rasi` from it.

## Check and reload

```sh
cd ~/.config/hypr
Hyprland --verify-config -c "$PWD/hyprland.lua"
python -m json.tool caelestia/shell.json >/dev/null
```

- **Super+Ctrl+R** reloads Hyprland. Check `hyprctl configerrors` if something looks wrong. Login programs run at the next login.
- **Super+Ctrl+Alt+R** restarts Caelestia if a bar or widget edit needs it.
