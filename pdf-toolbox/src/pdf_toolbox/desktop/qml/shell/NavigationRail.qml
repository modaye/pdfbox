import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    width: 72
    color: Theme.surface

    property string currentView: "workbench"
    property int runningCount: 0
    signal navigate(string view)

    readonly property var items: [
        {"key": "workbench", "label": "工作台", "icon": "icons/workbench.svg"},
        {"key": "document", "label": "文档", "icon": "icons/document.svg"},
        {"key": "tools", "label": "工具", "icon": "icons/tools.svg"},
        {"key": "batch", "label": "批处理", "icon": "icons/batch.svg"},
        {"key": "tasks", "label": "任务", "icon": "icons/tasks.svg"}
    ]

    Rectangle {
        anchors.right: parent.right
        width: 1
        height: parent.height
        color: Theme.border
    }

    ColumnLayout {
        anchors.top: parent.top
        anchors.topMargin: Theme.spaceSm
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Theme.spaceXs

        Repeater {
            model: root.items
            delegate: Rectangle {
                id: navItem
                readonly property bool active: root.currentView === modelData.key
                width: 56
                height: 54
                radius: Theme.radiusMd
                color: active ? Theme.accentSoft : (navMouse.containsMouse ? Theme.surfaceHover : "transparent")
                Behavior on color { ColorAnimation { duration: 90 } }

                ColumnLayout {
                    anchors.centerIn: parent
                    spacing: 3

                    Icon {
                        Layout.alignment: Qt.AlignHCenter
                        source: Qt.resolvedUrl("../" + modelData.icon)
                        size: 20
                        color: navItem.active ? Theme.accent : (navMouse.containsMouse ? Theme.text : Theme.textSecondary)
                    }

                    Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: modelData.label
                        font.pixelSize: 10
                        color: navItem.active ? Theme.accent : Theme.textMuted
                    }
                }

                Rectangle {
                    visible: modelData.key === "tasks" && root.runningCount > 0
                    anchors.top: parent.top
                    anchors.right: parent.right
                    anchors.topMargin: 3
                    anchors.rightMargin: 3
                    width: 16
                    height: 16
                    radius: 8
                    color: Theme.accent
                    Label {
                        anchors.centerIn: parent
                        text: root.runningCount
                        font.pixelSize: 9
                        font.weight: Font.Bold
                        color: "#ffffff"
                    }
                }

                MouseArea {
                    id: navMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.navigate(modelData.key)
                }
            }
        }
    }
}
