-- Session environment and programs launched once at login.
return function(terminal, session)
    hl.env("XCURSOR_SIZE", "24")
    hl.env("HYPRCURSOR_SIZE", "24")
    hl.env("MOZ_ENABLE_WAYLAND", "1")
    hl.env("QT_QPA_PLATFORM", "wayland;xcb")
    hl.env("GDK_BACKEND", "wayland,x11")
    hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
    hl.env("XDG_SESSION_TYPE", "wayland")
    hl.env("TERMINAL", terminal)

    hl.config({
        misc = {
            disable_hyprland_logo = true,
            disable_splash_rendering = true,
            mouse_move_enables_dpms = true,
            key_press_enables_dpms = true,
            allow_session_lock_restore = true,
        },
        ecosystem = {
            enforce_permissions = true,
            no_update_news = true,
            no_donation_nag = true,
        },
    })

    hl.permission({
        binary = "/usr/lib/xdg-desktop-portal-hyprland",
        type = "screencopy",
        mode = "allow",
    })

    hl.on("hyprland.start", function()
        hl.exec_cmd("hypridle")
        hl.exec_cmd("hyprsunset")
        hl.exec_cmd("/usr/lib/hyprpolkitagent/hyprpolkitagent")
        hl.exec_cmd(session .. " start") -- Caelestia
    end)
end
