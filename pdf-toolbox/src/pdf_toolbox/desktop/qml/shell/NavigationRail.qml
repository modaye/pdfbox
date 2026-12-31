import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

// The single dark surface in the app — an editorial spine against warm paper.
Rectangle {
    id: root
    width: Theme.railWidth
    color: Theme.ink

    property string currentView: "workbench"
    property int runningCount: 0
    signal navigate(string view)

    readonly property var items: [
        {"key": "workbench", "label": "工作台", "icon": "icons/workbench.svg"},
        {"key": "document", "label": "阅读", "icon": "icons/document.svg"},
        {"key": "tools", "label": "工具", "icon": "icons/tools.svg"},
        {"key": "batch", "label": "批处理", "icon": "icons/batch.svg"},
        {"key": "tasks", "label": "任务", "icon": "icons/tasks.svg"}
    ]

    ColumnLayout {
        anchors.top: parent.top
        anchors.topMargin: Theme.spaceLg
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: Theme.spaceXs

        Repeater {
            model: root.items
            delegate: Rectangle {
                id: navItem
                readonly property bool active: root.currentView === modelData.key
                width: 60
                height: 58
                radius: Theme.radiusSm
                color: active ? "#252320" : (navMouse.containsMouse ? "#1E1D1B" : "transparent")
                Behavior on color { ColorAnimation { duration: 110 } }

                Rectangle {
                    visible: navItem.active
                    anchors.left: parent.left
                    width: 3
                    height: 30
                    anchors.verticalCenter: parent.verticalCenter
                    color: Theme.clay
                }

                ColumnLayout {
                    anchors.centerIn: parent
                    spacing: 5

                    Icon {
                        Layout.alignment: Qt.AlignHCenter
                        source: Qt.resolvedUrl("../" + modelData.icon)
                        size: 20
                        color: navItem.active ? Theme.clay
                                              : (navMouse.containsMouse ? Theme.paper : Theme.stone)
                    }

                    Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: modelData.label
                        font.pixelSize: 10
                        font.weight: navItem.active ? Font.DemiBold : Font.Normal
                        color: navItem.active ? Theme.paper : Theme.stone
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
                    color: Theme.clay
                    Label {
                        anchors.centerIn: parent
                        text: root.runningCount
                        font.pixelSize: 9
                        font.weight: Font.Bold
                        color: Theme.paper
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

    Column {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.spaceLg
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 5

        Rectangle {
            width: 5
            height: 5
            radius: 2.5
            anchors.horizontalCenter: parent.horizontalCenter
            color: Theme.moss
        }
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "离线"
            font.pixelSize: 9
            color: Theme.stone
        }
    }
}
