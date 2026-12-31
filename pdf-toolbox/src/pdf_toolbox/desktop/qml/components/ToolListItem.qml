import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "."

ItemDelegate {
    id: root
    property string toolId: ""
    property string title: ""
    property string subtitle: ""
    property string category: ""
    property string risk: "low"
    property bool selected: false

    width: ListView.view ? ListView.view.width : implicitWidth
    implicitHeight: 66
    leftPadding: 0
    rightPadding: 0
    topPadding: 0
    bottomPadding: 0
    hoverEnabled: true

    background: Rectangle {
        color: root.selected ? Theme.claySoft : (root.hovered ? Theme.surfaceHover : "transparent")
        Behavior on color { ColorAnimation { duration: 100 } }

        Rectangle {
            visible: root.selected
            anchors.left: parent.left
            width: 3
            height: parent.height
            color: Theme.clay
        }
    }

    contentItem: RowLayout {
        Layout.leftMargin: Theme.spaceMd
        Layout.rightMargin: Theme.spaceMd
        spacing: Theme.spaceMd

        Rectangle {
            Layout.preferredWidth: 34
            Layout.preferredHeight: 34
            Layout.alignment: Qt.AlignVCenter
            radius: Theme.radiusSm
            color: root.selected ? Theme.surface : Theme.surfaceAlt
            Icon {
                anchors.centerIn: parent
                source: Qt.resolvedUrl("../icons/" + Theme.toolIcon(root.toolId, root.category))
                size: 18
                color: root.selected ? Theme.clay : Theme.inkSecondary
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2

            Label {
                Layout.fillWidth: true
                text: root.title
                font.family: Theme.uiFont
                font.pixelSize: Theme.fontMd
                font.weight: root.selected ? Font.DemiBold : Font.Medium
                color: root.selected ? Theme.ink : Theme.ink
                elide: Text.ElideRight
            }

            Label {
                Layout.fillWidth: true
                text: root.subtitle
                font.family: Theme.uiFont
                font.pixelSize: Theme.fontXs
                color: Theme.stoneDark
                elide: Text.ElideRight
                maximumLineCount: 1
            }
        }

        Item {
            visible: root.risk === "high" || root.risk === "critical" || root.risk === "medium"
            Layout.preferredWidth: 14
            Layout.preferredHeight: 14
            Layout.alignment: Qt.AlignVCenter
            Rectangle {
                anchors.centerIn: parent
                width: 6
                height: 6
                radius: 3
                color: Theme.riskColor(root.risk)
            }
            ToolTip.text: Theme.riskLabel(root.risk)
            ToolTip.visible: riskMouse.containsMouse
            MouseArea {
                id: riskMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
            }
        }
    }
}
