# Genome for Qtile

Edit shortcuts, groups, layouts and the screen in `config.py`. Change the palette and fonts in `theme.py`.

- `widgets/panel.py` assembles the bar. Keep the name `genome` and the `toggle_status` command for the dashboard in `~/.local/bin/genome-panel`.
- `widgets/` contains the menus. Session actions that close apps go through `Confirmation` in `power_menu.py`.
- `components/` styles qtile-extras controls and ties polling to the lifetime of a popup.
- `services/` reads system state and issues commands. These modules can be tested without importing Qtile.

## Sound

Click the speaker to open the sound menu. Click or drag the slider to set the volume from 0% to 100%. The **−** and **+** buttons, arrow keys, volume keys and scroll wheel adjust it in 5% steps. **M** or **Space** toggles mute. Changing the level while muted sets the volume you'll hear when you unmute. **Mixer** opens Wiremix, also available with **Super+A**.

The bar owns one `VolumeController` in `services/audio.py`. It updates the bar and open menu immediately, combines pending changes into the latest target and checks the result with `wpctl`. It listens for external changes via `pactl subscribe` and falls back to polling when the subscription is unavailable. Media keys and scrolling on the speaker reuse a Qtile overlay while the menu is closed.

## Clock and calendar

Click the **clock** for today's events only. The list includes all-day events and meetings that run past midnight. Click the **date** (the calendar icon on smaller screens) for the full month. Dots mark days with events. Click a day or use the arrow keys to change the selection. Scroll over the grid to move between months. **Today**, **Home** or **T** returns to today.

Scroll over either agenda or press **Page Up** and **Page Down** to see more events. Times use the system time zone. Both popups read local calendar data when opened and refresh every 30 seconds while visible.

### Calendar sources

- **System calendars** appear automatically when enabled and selected in Evolution Data Server. On Arch, install `evolution-data-server` and `python-gobject`, then manage calendars with Evolution or GNOME Calendar. The [calendar service](https://gnome.pages.gitlab.gnome.org/evolution-data-server/libecal/method.Client.generate_instances_sync.html) expands repeating events.
- **Local files** go in `~/.local/share/calendars/` or `$XDG_DATA_HOME/calendars/` if set. Subfolders like `Personal/` and `Work/` can hold separate calendars. Single events in standard `.ics` files work out of the box. For repeating events, install [`python-recurring-ical-events`](https://recurring-ical-events.readthedocs.io/en/stable/user-guide/examples.html) and reload Qtile.
- **iCloud later** can sync through [vdirsyncer’s iCloud setup](https://vdirsyncer.pimutils.org/en/stable/tutorials/icloud.html). Point its local calendar storage at `~/.local/share/calendars/icloud/` and use the `.ics` extension. Use an [Apple app-specific password](https://support.apple.com/en-us/102654) in the sync client. Run or schedule the sync there.

Qtile only reads events. Account credentials, synchronization and event edits stay with your calendar software.

## Wi-Fi menu

The bar and dashboard both open `widgets/wifi.py`. Click the switch or focus it and press Space. When Wi-Fi is on, use Refresh to scan. Scroll or use the arrow keys to move through networks. Enter joins a network and Escape cancels password entry.

`services/wifi_state.py` handles browsing, password entry and pending commands. `services/network.py` talks to NetworkManager over D-Bus. Saved profiles connect directly. New personal networks use a masked prompt, and **Set up…** opens `nmtui` for more complex settings. **Super+Shift+N** opens those settings directly.

Both wireless menus share the switch, list layout and focus handling in `components/radio.py` and the rows in `components/device.py`.

## Bluetooth menu

Click the header switch or focus it and press Space to toggle Bluetooth. Search and device rows appear only after the adapter reports that it is on.

`services/bluetooth_state.py` defines the adapter snapshot and the menu's interaction state. `power_action`, `scan_action` and `show_devices` determine visibility. `allows()` determines whether a control accepts input.

| Current state | Event | Next state |
| --- | --- | --- |
| Browsing | Select power, scan or a device | Running |
| Running | BlueZ requests a code or confirmation | Asking |
| Asking | Edit a PIN or passkey | Asking with updated input |
| Asking | Answer, decline or receive cancellation | Running until BlueZ finishes |
| Running | Command completes | Browsing with the latest devices and feedback |

Only browsing accepts background polls. A pairing reply goes directly to the waiting agent because the current command is waiting for that reply. The popup releases its private BlueZ connection when closed.

`services/bluetooth.py` handles BlueZ operations and `services/pairing.py` handles agent requests. `widgets/bluetooth_view.py` formats the state. `widgets/bluetooth.py` handles Qtile input, scheduling and drawing.

## Dependencies

This setup uses Qtile 0.37.1, qtile-extras 0.37.1, dbus-fast, Adwaita and CaskaydiaCove Nerd Font Propo. It uses the existing Genome wallpaper and the local scripts `genome-panel`, `laptop-control` and `night-light`.

Install the matching [qtile-extras release](https://pypi.org/project/qtile-extras/0.37.1/) in Qtile's Python environment when setting up a new machine. On this laptop, `config.py` also looks in `~/.local/share/qtile/qtile-extras-0.37.1` for a local copy of the full wheel. The installed package takes precedence.

## Check and reload

Run `qtile check -c ~/.config/qtile/config.py`, then press **Super+Ctrl+R** in Qtile. Press **Esc** to dismiss a popup.
