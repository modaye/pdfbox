import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "."

Control {
    id: root

    property alias text: editor.text
    property alias placeholderText: editor.placeholderText
    property color textColor: Theme.ink
    property color placeholderColor: Theme.stone

    signal accepted()

    implicitHeight: 38
    padding: 0
    focusPolicy: Qt.StrongFocus

    background: Rectangle {
        radius: Theme.radiusSm
        color: Theme.surface
        border.width: editor.activeFocus ? 1.5 : 1
        border.color: editor.activeFocus ? Theme.clay : Theme.ruleStrong
        Behavior on border.color { ColorAnimation { duration: 110 } }
    }

    contentItem: RowLayout {
        spacing: Theme.spaceSm

        Item {
            Layout.preferredWidth: 16
            Layout.preferredHeight: 16
            Layout.leftMargin: Theme.spaceMd
            Icon {
                anchors.fill: parent
                source: Qt.resolvedUrl("../icons/search.svg")
                color: editor.activeFocus ? Theme.clay : Theme.stoneDark
                size: 16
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
            font.family: Theme.uiFont
            font.pixelSize: Theme.fontMd
            color: root.textColor
            placeholderTextColor: root.placeholderColor
            background: Item {}
            onAccepted: root.accepted()
        }

        ToolButton {
            visible: editor.text.length > 0
            Layout.preferredWidth: 26
            Layout.preferredHeight: 26
            Layout.rightMargin: Theme.spaceXs
            icon.source: Qt.resolvedUrl("../icons/close.svg")
            icon.color: Theme.stoneDark
            icon.width: 14
            icon.height: 14
            onClicked: {
                editor.clear()
                editor.forceActiveFocus()
            }
        }
    }

    function forceFocus() { editor.forceActiveFocus() }
}
