-- A closed lid may turn off the laptop screen only when a separate display is usable.
local function panelState(panel)
    local lid = io.open("/proc/acpi/button/lid/LID/state", "r")
    local state = lid and lid:read("*l") or ""
    if lid then lid:close() end

    local external, panelEnabled = false, nil
    for _, monitor in ipairs(hl.get_monitors({ all = true })) do
        local name = monitor.name
        if name == panel.output then
            panelEnabled = monitor.enabled
        elseif monitor.enabled and not monitor.is_mirror and (name:match("^DP%-") or name:match("^HDMI%-")) then
            external = true
        end
    end
    local docked = external and state:find("closed", 1, true) ~= nil
    return docked, panelEnabled
end

return function(panel)
    local function updatePanel()
        local docked, panelEnabled = panelState(panel)
        -- A delayed lid or hotplug update must not wake an idle display.
        if docked and panelEnabled then
            hl.monitor({ output = panel.output, disabled = true })
        elseif not docked and panelEnabled == false then
            hl.monitor(panel)
        end
    end

    -- Wait for lid and connector events to settle before reading the outputs.
    local function schedulePanelUpdate()
        hl.timer(updatePanel, { timeout = 300, type = "oneshot" })
    end

    -- Hypridle calls these globals by name from hypridle.conf.
    function idleDisplays()
        hl.dispatch(hl.dsp.dpms({ action = "off" }))
    end

    function resumeDisplays()
        hl.dispatch(hl.dsp.dpms({ action = "on" }))
        schedulePanelUpdate()
        -- A USB-C dock can renegotiate DisplayPort after the first update.
        hl.timer(updatePanel, { timeout = 2500, type = "oneshot" })
    end

    hl.on("hyprland.start", schedulePanelUpdate)
    hl.on("monitor.added", schedulePanelUpdate)
    hl.on("monitor.removed", schedulePanelUpdate)
    hl.on("config.reloaded", function()
        -- The config checker emits this event without monitors and cannot run a timer.
        if #hl.get_monitors({ all = true }) > 0 then
            schedulePanelUpdate()
        end
    end)

    hl.bind("switch:on:Lid Switch", schedulePanelUpdate, { locked = true, description = "Lid closed" })
    hl.bind("switch:off:Lid Switch", schedulePanelUpdate, { locked = true, description = "Lid opened" })
end
