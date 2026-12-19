import QtQuick
import QtQuick.Controls

Rectangle {
    id: root
    width: 1280
    height: 800
    gradient: Gradient {
        GradientStop { position: 0; color: "#0a1428" }
        GradientStop { position: 0.62; color: "#465884" }
        GradientStop { position: 1; color: "#dd8d83" }
    }
    property bool preview: false
    property bool busy: false
    property date now: new Date()
    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"), w = width, h = height
            if (!w || !h) return
            c.clearRect(0,0,w,h)
            for (var i=1; i<135; i++) {
                c.fillStyle = i%4 ? "#7483a0" : "#ffebcd"
                c.fillRect(w*((i*317)%139)/139,h*((i*i*53)%293)/510,1.5,1.5)
            }
            var r = Math.min(w,h)*0.094
            c.fillStyle = "#ffdbaf"
            c.beginPath()
            c.arc(w*0.76,h*0.39,r,0,Math.PI*2)
            c.fill()
            var colors = ["#394668","#243451","#162540","#0c192d"]
            for (var j=0; j<4; j++) {
                c.fillStyle = colors[j]
                c.beginPath()
                c.moveTo(0,h)
                for (var k=0; k<=320; k++) {
                    var x=k/320
                    var y=0.59+j*0.105+0.083*Math.sin(7*x+2*j)+0.036*Math.sin(23*x+4*j)+0.012*Math.cos(68*x+j)+0.005*Math.sin(184*x)
                    c.lineTo(x*w,y*h)
                }
                c.lineTo(w,h)
                c.closePath()
                c.fill()
            }
        }
    }
    Column {
        anchors.left: parent.left
        anchors.leftMargin: parent.width*0.12
        anchors.verticalCenter: parent.verticalCenter
        spacing: 12
        width: Math.min(342,root.width*0.76)
        Text { text: "ARCH LINUX    /    QTILE"; color: "#b9d9ff"; font.letterSpacing: 3; font.pixelSize: 12 }
        Text { text: Qt.formatTime(root.now,"HH:mm"); color: "white"; font.pixelSize: 76; font.weight: Font.Light }
        Text { text: Qt.formatDate(root.now,"dddd, d MMMM"); color: "#eef3ff"; font.pixelSize: 19; bottomPadding: 18 }
        component Entry: TextField {
            width: parent.width
            height: 50
            leftPadding: 16
            color: "white"
            placeholderTextColor: "#bdc9df"
            font.pixelSize: 17
            enabled: !root.busy && !root.preview
            background: Rectangle {
                radius: 9
                color: "#e5101c32"
                border.color: parent.activeFocus ? "#ffdbaf" : "#526586"
            }
        }
        Entry {
            id: account
            placeholderText: "Username"
            text: userModel.lastUser || "user"
            onAccepted: password.forceActiveFocus()
        }
        Entry {
            id: password
            placeholderText: root.preview ? "Preview only • no login" : "Password"
            echoMode: TextInput.Password
            onAccepted: root.submit()
        }
        Button {
            width: parent.width
            height: 50
            enabled: !root.busy
            contentItem: Text {
                text: root.preview ? "Close preview" : root.busy ? "Signing in…" : "Sign in to Qtile  →"
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                font.pixelSize: 17
                font.bold: true
                color: "#11203a"
            }
            background: Rectangle { radius: 9; color: parent.down ? "#efba92" : parent.hovered ? "#ffebd1" : "#ffdbaf" }
            onClicked: root.submit()
        }
        Text { id: feedback; height: 24; color: "white"; font.pixelSize: 15 }
    }
    Text {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 28
        color: "#e0ebff"
        font.pixelSize: 16
        text: "TTY    Ctrl + Alt + F3"
    }
    Component.onCompleted: password.forceActiveFocus()
    function submit() {
        if (preview) { Qt.quit(); return }
        if (busy || !account.text.trim()) return
        feedback.text = ""
        busy = true
        sddm.login(account.text.trim(),password.text,0)
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            password.clear()
            feedback.text = "Sign-in failed. Try again."
            password.forceActiveFocus()
        }
    }
}
