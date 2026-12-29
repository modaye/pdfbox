import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Drawer {
    id: root
    objectName: "taskDrawer"
    edge: Qt.RightEdge
    width: 380
    height: parent ? parent.height : 800
    modal: false
    interactive: true
    padding: 0
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent

    signal openAllTasksRequested()

    background: Rectangle {
        color: Theme.surface
        Rectangle {
            anchors.left: parent.left
            width: 1
            height: parent.height
            color: Theme.border
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.spaceLg
            Layout.rightMargin: Theme.spaceSm
            Layout.topMargin: Theme.spaceMd
            Layout.bottomMargin: Theme.spaceMd
            spacing: Theme.spaceSm

            Label {
                text: "任务"
                font.pixelSize: 18
                font.weight: Font.DemiBold
                color: Theme.text
            }
            Label {
                Layout.fillWidth: true
                text: app.tasks.runningCount > 0 ? app.tasks.runningCount + " 个运行中" : app.tasks.tasks.count + " 条记录"
                font.pixelSize: Theme.fontXs
                color: app.tasks.runningCount > 0 ? Theme.accent : Theme.textMuted
            }
            ToolButton {
                text: "×"
                font.pixelSize: 18
                onClicked: root.close()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.border
        }

        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            topMargin: Theme.spaceMd
            bottomMargin: Theme.spaceMd
            spacing: Theme.spaceSm
            model: app.tasks.tasks
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: TaskCard {
                width: ListView.view.width - Theme.spaceLg * 2
                x: Theme.spaceLg
                compact: true
                toolId: model.toolId
                status: model.status
                detail: model.detail
                artifactsJson: model.artifactsJson
            }
        }

        EmptyState {
            visible: app.tasks.tasks.count === 0
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: Theme.spaceXxl
            glyph: "任"
            title: "还没有任务记录"
            hint: "运行工具后，进度与结果会显示在这里"
        }
        Item {
            Layout.fillHeight: true
            visible: app.tasks.tasks.count === 0
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.border
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Theme.spaceMd
            Button {
                Layout.fillWidth: true
                flat: true
                text: "查看全部任务"
                onClicked: {
                    root.close()
                    root.openAllTasksRequested()
                }
            }
        }
    }
}
