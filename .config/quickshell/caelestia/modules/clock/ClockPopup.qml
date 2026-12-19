pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Wayland
import Caelestia.Config
import qs.components
import qs.components.containers
import qs.components.effects
import qs.components.misc
import qs.modules.background
import qs.services

Scope {
    CustomShortcut {
        name: "clock"
        description: "Show current time"
        onPressed: {
            popup.targetScreen = ShellState.forActive()?.modelData ?? Quickshell.screens[0];
            popup.active = true;
            hideTimer.restart();
        }
    }

    Timer {
        id: hideTimer

        interval: 3000
        onTriggered: popup.active = false
    }

    LazyLoader {
        id: popup

        property ShellScreen targetScreen

        StyledWindow {
            name: "clock"
            screen: popup.targetScreen
            anchors.top: true
            implicitWidth: plate.implicitWidth + plate.Tokens.padding.large * 2
            implicitHeight: plate.implicitHeight + plate.Tokens.padding.large * 2
            WlrLayershell.layer: WlrLayer.Overlay
            exclusionMode: ExclusionMode.Normal
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            mask: Region {}

            StyledRect {
                id: plate

                anchors.centerIn: parent
                implicitWidth: clock.implicitWidth + Tokens.padding.large
                implicitHeight: clock.implicitHeight + Tokens.padding.large
                radius: Tokens.rounding.extraLarge
                color: Colours.palette.m3surface
                border.width: 1
                border.color: Qt.alpha(Colours.palette.m3outlineVariant, 0.6)

                Elevation {
                    anchors.fill: parent
                    radius: plate.radius
                    level: 3
                    z: -1
                }
            }

            DesktopClock {
                id: clock

                anchors.centerIn: plate
                clockScale: 0.5
                wallpaper: plate
                absX: x - plate.x
                absY: y - plate.y
            }
        }
    }
}
