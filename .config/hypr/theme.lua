-- Hyprland windows and gaps. The bar and desktop clock use caelestia/shell.json.
hl.config({
    general = {
        gaps_in = 5,
        gaps_out = 10,
        gaps_workspaces = 20,
        border_size = 1,
        col = {
            active_border = "rgba(9cd0d4e6)",
            inactive_border = "rgba(a2adae22)",
        },
    },
    decoration = {
        rounding = 15,
        rounding_power = 2,
        blur = {
            enabled = true,
            size = 8,
            passes = 2,
            new_optimizations = true,
            popups = true,
        },
        shadow = {
            enabled = true,
            range = 15,
            render_power = 4,
            color = "rgba(04101244)",
        },
    },
    misc = { background_color = "rgb(131b1c)" },
})

-- Use fades for Caelestia drawers and skip animation for the screenshot picker.
hl.layer_rule({ match = { namespace = "caelestia-(border-exclusion|area-picker)" }, no_anim = true })
hl.layer_rule({ match = { namespace = "caelestia-(drawers|background)" }, animation = "fade" })
