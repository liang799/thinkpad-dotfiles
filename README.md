# ThinkPad dotfiles

My Arch Linux setup has two desktop sessions. The paths here mirror my home directory.

| Session | Configuration | Terminal | Launcher |
| --- | --- | --- | --- |
| Hyprland on Wayland | [Hyprland and Caelestia](.config/hypr/README.md) | Kitty | Caelestia |
| Qtile on X11 | [Genome for Qtile](.config/qtile/README.md) | Alacritty | Rofi |

In either session, **Super+Return** opens a terminal, **Super+D** opens the launcher, **Super+G** opens the dashboard and **Super+Ctrl+R** reloads the window manager.

## Restoring a setup

Back up your existing settings, then copy the files you need into the matching paths under `$HOME`. Preserve executable bits and symbolic links with `cp -a`. Review paths containing `/home/user` on other machines. The Bash login profile starts X on tty1.

- **Hyprland** uses the [Caelestia settings](.config/caelestia/shell.json) and [custom Quickshell widgets](.config/quickshell/caelestia/modules/bar/components/). Install Caelestia first. The other Quickshell files link to `/etc/xdg/quickshell/caelestia`. Apply a Caelestia theme to generate the Rofi confirmation dialog and select a local wallpaper.
- **Qtile** uses the [helper scripts](.local/bin/), [Picom settings](.local/share/genome/picom.conf) and [night light service](.config/systemd/user/qtile-night-light.service). Install the Adwaita icons and put your own wallpaper at `~/.local/share/genome/desktop.png`.
- **Nightfall** includes the [SDDM theme](.local/share/nightfall/) and [XSecureLock prompt](.local/share/nightfall-lock/prompt/README.md). After installing the theme at `/usr/share/sddm/themes/nightfall`, run `~/.local/share/nightfall-lock/render-scenery` to generate the lock background.

## Private settings

Keep account files outside the checkout. Copy the examples into your home directory only if you need a new config.

- For **aerc**, copy [accounts.conf.example](.config/aerc/accounts.conf.example) to `~/.config/aerc/accounts.conf` with permissions `0600`. Update the sender, usernames and lookup addresses. The example reads the mail app password from the system keyring. To store it, replace the address below and enter the password at the prompt.

  ```sh
  secret-tool store --label='aerc mail' service aerc account you@example.org
  ```

- For **Spotatui**, copy [config.yml.example](.config/spotatui/config.yml.example) to `~/.config/spotatui/config.yml`. Configure the player and sign in locally.
