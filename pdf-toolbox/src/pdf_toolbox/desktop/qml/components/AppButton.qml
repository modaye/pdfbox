import QtQuick
import QtQuick.Controls
import Toolbox.UI 1.0

// Flat, typographic button without Material elevation or ripple chrome.
Control {
    id: root
    property string text: ""
    property string variant: "secondary" // primary | secondary | quiet | danger
    property bool highlighted: false
    property int buttonHeight: 36
    property int buttonRadius: Theme.radiusSm

    signal clicked()

    implicitHeight: buttonHeight
    implicitWidth: label.implicitWidth + 28
    focusPolicy: Qt.StrongFocus

    readonly property bool isPrimary: root.highlighted || root.variant === "primary"
    readonly property bool isDanger: root.variant === "danger"
    readonly property bool isQuiet: root.variant === "quiet"

    background: Rectangle {
        radius: buttonRadius
        color: root.isPrimary
               ? (btnMouse.containsMouse ? Theme.clayHover : Theme.clay)
               : (root.isDanger
                  ? (btnMouse.containsMouse ? Theme.rust : Theme.danger)
                  : (root.isQuiet
                     ? (btnMouse.containsMouse ? Theme.surfaceHover : "transparent")
                     : (btnMouse.containsMouse ? Theme.surfaceHover : Theme.surface)))
        border.width: (!root.isPrimary && !root.isQuiet && !root.isDanger) ? 1 : 0
        border.color: Theme.ruleStrong
        Behavior on color { ColorAnimation { duration: 110 } }
    }

    contentItem: Label {
        id: label
        text: root.text
        font.family: Theme.uiFont
        font.pixelSize: Theme.fontMd
        font.weight: root.isPrimary ? Font.DemiBold : Font.Medium
        color: root.isPrimary || root.isDanger ? Theme.surface
                                               : (root.isQuiet && btnMouse.containsMouse ? Theme.clay : Theme.ink)
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }

    MouseArea {
        id: btnMouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }

    Keys.onReturnPressed: root.clicked()
    Keys.onEnterPressed: root.clicked()
}
