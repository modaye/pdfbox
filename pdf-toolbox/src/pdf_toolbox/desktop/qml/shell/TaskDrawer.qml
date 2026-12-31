import QtQuick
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
        color: Theme.paper
        Rectangle {
            anchors.left: parent.left
            width: 1
            height: parent.height
            color: Theme.ruleStrong
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.spaceXl
            Layout.rightMargin: Theme.spaceMd
            Layout.topMargin: Theme.spaceLg
            Layout.bottomMargin: Theme.spaceMd
            spacing: Theme.spaceSm

            Label {
                text: "任务记录"
                font.family: Theme.displayFont
                font.pixelSize: 18
                font.weight: Font.DemiBold
                color: Theme.ink
            }
            Label {
                Layout.fillWidth: true
                text: app.tasks.runningCount > 0 ? app.tasks.runningCount + " 个进行中" : app.tasks.tasks.count + " 条"
                font.pixelSize: Theme.fontXs
                color: app.tasks.runningCount > 0 ? Theme.clay : Theme.stoneDark
            }
            ToolButton {
                icon.source: Qt.resolvedUrl("../icons/close.svg")
                icon.color: Theme.stoneDark
                icon.width: 16
                icon.height: 16
                onClicked: root.close()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.rule
        }

        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            topMargin: Theme.spaceSm
            bottomMargin: Theme.spaceSm
            spacing: 0
            model: app.tasks.tasks
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: TaskCard {
                width: ListView.view.width - Theme.spaceXl * 2
                x: Theme.spaceXl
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
            glyph: "任务"
            title: "还没有任务记录"
            hint: "运行工具后，进度与产物会汇总在这里"
        }
        Item {
            Layout.fillHeight: true
            visible: app.tasks.tasks.count === 0
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.rule
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Theme.spaceMd
            AppButton {
                Layout.fillWidth: true
                variant: "quiet"
                text: "查看全部任务"
                onClicked: {
                    root.close()
                    root.openAllTasksRequested()
                }
            }
        }
    }
}
