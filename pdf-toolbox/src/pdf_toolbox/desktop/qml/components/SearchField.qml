import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "."

Control {
    id: root

    property alias text: editor.text
    property alias placeholderText: editor.placeholderText
    property color textColor: Theme.text
    property color placeholderColor: Theme.textMuted

    signal accepted()

    implicitHeight: 40
    padding: 0
    focusPolicy: Qt.StrongFocus

    background: Rectangle {
        radius: Theme.radiusMd
        color: Theme.surface
        border.width: editor.activeFocus ? 1.5 : 1
        border.color: editor.activeFocus ? Theme.accent : Theme.borderStrong
        Behavior on border.color { ColorAnimation { duration: 100 } }
    }

    contentItem: RowLayout {
        spacing: Theme.spaceSm

        Item {
            Layout.preferredWidth: 18
            Layout.preferredHeight: 18
            Layout.leftMargin: Theme.spaceMd
            Icon {
                anchors.fill: parent
                source: Qt.resolvedUrl("../icons/search.svg")
                color: Theme.textMuted
                size: 17
            }
        }

        TextField {
            id: editor
            Layout.fillWidth: true
            Layout.fillHeight: true
            leftPadding: 0
            rightPadding: 0
            topPadding: 0
            bottomPadding: 0
            selectByMouse: true
            font.pixelSize: Theme.fontSm
            color: root.textColor
            placeholderTextColor: root.placeholderColor
            background: Item {}
            onAccepted: root.accepted()
        }

        ToolButton {
            visible: editor.text.length > 0
            Layout.preferredWidth: 28
            Layout.preferredHeight: 28
            Layout.rightMargin: Theme.spaceXs
            text: "×"
            font.pixelSize: 18
            onClicked: {
                editor.clear()
                editor.forceActiveFocus()
            }
        }
    }
}
