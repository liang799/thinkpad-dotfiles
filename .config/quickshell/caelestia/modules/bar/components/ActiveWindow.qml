pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Caelestia.Config
import Caelestia.I18n
import Caelestia.State
import qs.components
import qs.services

Item {
    id: root

    required property var bar
    required property Brightness.Monitor monitor
    property color colour: Colours.palette.m3primary

    readonly property string appClass: Hypr.activeToplevel?.lastIpcObject?.class ?? ""
    readonly property string appName: appClass ? DesktopEntries.heuristicLookup(appClass)?.name ?? "" : ""
    // Codex rotates the first character while working. Keep the pulse continuous across frames.
    readonly property string rawTitle: Hypr.activeToplevel?.title?.trim() ?? ""
    readonly property bool hasSpinner: /^[⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏](?:\s|$)/.test(rawTitle)
    readonly property bool busy: hasSpinner || /^loading(?:…|\.{3})$/i.test(windowTitle)

    readonly property string windowTitle: {
        const title = hasSpinner ? rawTitle.slice(1).trim() : rawTitle;
        if (!title)
            return Tr.trCtx("Desktop", "shown when no window is focused");

        // Keep separators inside page names and project titles.
        const parts = title.match(/^(.+)\s+[-–—|]\s+(.+)$/);
        if (!parts)
            return title;
        if (Config.bar.activeWindow.compact)
            return parts[2];
        const suffix = parts[2].toLowerCase();
        if (suffix === appName.toLowerCase() || suffix === appClass.toLowerCase()
                || (suffix === "mozilla firefox" && appClass.toLowerCase().includes("firefox")))
            return parts[1].trim();
        return title;
    }

    property bool animateTitleChange: true
    readonly property int maxHeight: {
        const otherModules = bar.children.filter(c => c.entryId && c.item !== this && c.entryId !== "spacer");
        const otherHeight = otherModules.reduce((acc, curr) => acc + (curr.item.nonAnimHeight ?? curr.height), 0);
        // Length - 2 cause repeater counts as a child
        return bar.height - otherHeight - bar.spacing * (bar.children.length - 1) - bar.vPadding * 2;
    }
    property Title current: text1

    function levenshteinGreaterThan(first: string, second: string, threshold: int): bool {
        if (Math.abs(first.length - second.length) > threshold)
            return true;
        if (first === second)
            return false;

        const rows = first.length;
        const columns = second.length;
        const beyond = threshold + 1;

        let previous = new Array(columns + 1).fill(beyond);
        let current = new Array(columns + 1).fill(beyond);

        for (let j = 0; j <= Math.min(columns, threshold); j++)
            previous[j] = j;

        for (let i = 1; i <= rows; i++) {
            const start = Math.max(1, i - threshold);
            const end = Math.min(columns, i + threshold);

            current[0] = Math.min(i, beyond);
            if (start > 1)
                current[start - 1] = beyond;

            let minDistance = current[0];

            for (let j = start; j <= end; j++) {
                const substitutionCost = first[i - 1] === second[j - 1] ? 0 : 1;
                current[j] = Math.min(current[j - 1] + 1, previous[j] + 1, previous[j - 1] + substitutionCost);
                minDistance = Math.min(minDistance, current[j]);
            }

            if (minDistance > threshold)
                return true;

            if (end < columns)
                current[end + 1] = beyond;

            const swap = previous;
            previous = current;
            current = swap;
        }

        return previous[columns] > threshold;
    }

    readonly property int titleInset: Tokens.padding.large * 2 + dot.height + Tokens.spacing.medium

    clip: true
    implicitWidth: Tokens.sizes.bar.innerWidth
    implicitHeight: titleInset + Math.ceil(current.implicitWidth)

    Loader {
        asynchronous: true
        anchors.fill: parent
        active: !Config.bar.activeWindow.showOnHover

        sourceComponent: MouseArea {
            cursorShape: Qt.PointingHandCursor
            hoverEnabled: true
            onPositionChanged: {
                const popouts = root.bar.popouts;
                if (popouts.hasCurrent && popouts.currentName !== "activewindow")
                    popouts.hasCurrent = false;
            }
            onClicked: {
                const popouts = root.bar.popouts;
                if (popouts.hasCurrent) {
                    popouts.hasCurrent = false;
                } else {
                    popouts.currentName = "activewindow";
                    popouts.currentCenter = root.mapToItem(root.bar, 0, root.implicitHeight / 2).y;
                    popouts.hasCurrent = true;
                }
            }
        }
    }

    Rectangle {
        id: dot

        anchors.top: parent.top
        anchors.topMargin: Tokens.padding.large
        anchors.horizontalCenter: parent.horizontalCenter

        width: 8
        height: width
        radius: width / 2
        color: root.colour

        SequentialAnimation on opacity {
            running: dot.visible && root.busy && !RuntimeState.gameMode && root.Tokens.anim.durations.scale > 0
            loops: Animation.Infinite
            onRunningChanged: if (!running) dot.opacity = 1

            NumberAnimation { from: 1; to: 0.4; duration: 1250; easing.type: Easing.InOutSine }
            NumberAnimation { from: 0.4; to: 1; duration: 1250; easing.type: Easing.InOutSine }
        }
    }

    Title {
        id: text1
    }

    Title {
        id: text2
    }

    TextMetrics {
        id: metrics

        text: root.windowTitle
        font.family: "Roboto"
        font.pixelSize: Math.floor(13 * root.Config.appearance.font.scale)
        font.weight: Font.Medium
        font.letterSpacing: 0
        elide: Qt.ElideRight
        elideWidth: Math.max(0, root.maxHeight - root.titleInset)

        onTextChanged: {
            root.animateTitleChange = root.levenshteinGreaterThan(root.current.text, elidedText, 2);
            const next = root.current === text1 ? text2 : text1;
            next.text = elidedText;
            root.current = next;
        }
        onElideWidthChanged: root.current.text = elidedText
    }

    Behavior on implicitHeight {
        Anim {}
    }

    component Title: StyledText {
        id: text

        anchors.horizontalCenter: dot.horizontalCenter
        anchors.top: dot.bottom
        anchors.topMargin: Tokens.spacing.medium

        font: metrics.font
        color: Colours.palette.m3onSurface
        opacity: root.current === this ? 1 : 0
        horizontalAlignment: Text.AlignLeft

        transform: [
            Translate {
                x: root.Config.bar.activeWindow.inverted ? -text.implicitWidth + text.implicitHeight : 0
            },
            Rotation {
                angle: root.Config.bar.activeWindow.inverted ? 270 : 90
                origin.x: text.implicitHeight / 2
                origin.y: text.implicitHeight / 2
            }
        ]

        width: implicitHeight
        height: implicitWidth

        Behavior on opacity {
            enabled: root.animateTitleChange

            Anim {
                type: Anim.DefaultEffects
            }
        }
    }
}
