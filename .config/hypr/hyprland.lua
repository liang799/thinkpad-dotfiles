-- Hyprland shortcuts, layout and screens. See README.md for the bar and themes.
local home = os.getenv("HOME")
local here = home .. "/.config/hypr/"
local session = here .. "session"
local laptop = home .. "/.local/bin/laptop-control"

-- Applications
-- Caelestia also has its own launch commands in shell.json under general.apps.
local terminal = "kitty"
local browser = "firefox"
local mixer = terminal .. " wiremix"
local systemMonitor = terminal .. " btop"
local networkSettings = terminal .. " nmtui"

-- Use bind for Hyprland actions and run for programs.
local function bind(keys, action, description, options)
    options = options or {}
    options.description = description
    hl.bind(keys, action, options)
end

local function run(keys, command, description, options)
    bind(keys, hl.dsp.exec_cmd(command), description, options)
end

-- Shortcuts
run("SUPER + Return", terminal, "Open terminal")
run("SUPER + B", browser, "Open browser")
run("SUPER + A", mixer, "Audio mixer")
run("SUPER + M", systemMonitor, "System monitor")
run("SUPER + SHIFT + N", networkSettings, "Network settings")
run("SUPER + R", "rofi -show run -terminal " .. terminal, "Run command")
run("SUPER + SHIFT + D", "rofi -show drun -terminal " .. terminal, "Rofi app launcher")
run("Print", "caelestia screenshot", "Take screenshot")
run("SUPER + SHIFT + S", "caelestia screenshot -r -f", "Capture a region")

-- Caelestia
bind("SUPER + C", hl.dsp.global("caelestia:clock"), "Show current time")
bind("SUPER + D", hl.dsp.global("caelestia:launcher"), "App launcher")
bind("SUPER + space", hl.dsp.global("caelestia:launcher"), "App launcher")
bind("SUPER + SUPER_L", hl.dsp.global("caelestia:launcher"), "Tap Super for apps", { release = true })
bind("SUPER + G", hl.dsp.global("caelestia:dashboard"), "Dashboard")
bind("SUPER + N", hl.dsp.global("caelestia:sidebar"), "Notifications")
bind("SUPER + Escape", hl.dsp.global("caelestia:session"), "Power menu")
bind("SUPER + U", hl.dsp.global("caelestia:utilities"), "Utilities")

-- Laptop and session
run("SUPER + P", laptop .. " power", "Toggle battery saver")
run("SUPER + I", session .. " night", "Pause or resume night light")
run("SUPER + SHIFT + X", session .. " lock", "Lock screen")
run("SUPER + CTRL + Q", session .. " logout", "Confirm logout")
run("SUPER + CTRL + R", "hyprctl reload", "Reload Hyprland")
run("SUPER + CTRL + ALT + R", session .. " restart", "Restart Caelestia")

-- Hardware keys also work on the lock screen.
local function hardware(key, command, description, repeating)
    run(key, command, description, { locked = true, repeating = repeating or false })
end

hardware("XF86MonBrightnessUp", laptop .. " 5", "Brightness up", true)
hardware("XF86MonBrightnessDown", laptop .. " -5", "Brightness down", true)
hardware("XF86AudioRaiseVolume", "wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+", "Volume up", true)
hardware("XF86AudioLowerVolume", "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-", "Volume down", true)
hardware("XF86AudioMute", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle", "Mute speakers")
hardware("XF86AudioMicMute", "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle", "Mute microphone")
hardware("XF86AudioPlay", "playerctl play-pause", "Play or pause")
hardware("XF86AudioPause", "playerctl play-pause", "Play or pause")
hardware("XF86AudioNext", "playerctl next", "Next track")
hardware("XF86AudioPrev", "playerctl previous", "Previous track")

-- Window management
local window = hl.dsp.window
bind("SUPER + Q", window.close(), "Close window")
bind("SUPER + F", window.fullscreen({ mode = "fullscreen" }), "Toggle fullscreen")
bind("SUPER + T", window.float({ action = "toggle" }), "Toggle floating")
bind("SUPER + Tab", window.cycle_next(), "Next window")
bind("SUPER + SHIFT + Return", hl.dsp.layout("togglesplit"), "Toggle split direction")

-- H/J/K/L and the arrow keys focus windows. Hold Shift to move them.
for key, direction in pairs({ h = "left", j = "down", k = "up", l = "right" }) do
    for _, shortcut in ipairs({ key, direction }) do
        bind("SUPER + " .. shortcut, hl.dsp.focus({ direction = direction }), "Focus " .. direction)
        bind("SUPER + SHIFT + " .. shortcut, window.move({ direction = direction }), "Move " .. direction)
    end
end

local function resize(key, x, y, description)
    local action = window.resize({ x = x, y = y, relative = true })
    bind("SUPER + CTRL + " .. key, action, description, { repeating = true })
end

resize("h", -40, 0, "Decrease width")
resize("l",  40, 0, "Increase width")
resize("k", 0, -40, "Decrease height")
resize("j", 0,  40, "Increase height")

-- Workspaces 1 through 10 use the number row, with 0 for workspace 10.
for workspace = 1, 10 do
    local key = workspace % 10
    bind("SUPER + " .. key, hl.dsp.focus({ workspace = workspace }), "Workspace " .. workspace)
    bind("SUPER + SHIFT + " .. key, window.move({ workspace = workspace }), "Move to workspace " .. workspace)
end

-- Mouse, keyboard and touchpad
bind("SUPER + mouse:272", window.drag(), "Drag with left button", { mouse = true })
bind("SUPER + mouse:273", window.resize(), "Resize with right button", { mouse = true })
hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })
hl.config({
    input = {
        kb_layout = "us",
        follow_mouse = 1,
        touchpad = {
            tap_to_click = true,
            natural_scroll = false,
            disable_while_typing = true,
        },
    },
})

-- Layout
hl.config({
    general = { layout = "dwindle", resize_on_border = true },
    dwindle = { preserve_split = true, smart_resizing = true },
})

-- Apps such as Kitty may restore a maximized window over the other tiles.
hl.window_rule({
    name = "keep-tiled-windows-tiled",
    match = { float = false },
    suppress_event = "maximize",
})

-- Screens
local panel = { output = "eDP-1", mode = "preferred", position = "0x0", scale = 1.5, disabled = false }
hl.monitor(panel)
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

-- Startup
-- Animations from github.com/caelestia-dots/caelestia (GPL-3.0).
dofile(here .. "animations.lua")
dofile(here .. "theme.lua")

local setupDisplays = dofile(here .. "services/displays.lua")
local setupSession = dofile(here .. "services/startup.lua")
setupDisplays(panel)
setupSession(terminal, session)
