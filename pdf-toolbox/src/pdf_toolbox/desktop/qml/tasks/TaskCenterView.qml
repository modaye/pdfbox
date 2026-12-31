import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.paper

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.spacePage
            Layout.rightMargin: Theme.spacePage
            Layout.topMargin: Theme.spaceXxl
            Layout.bottomMargin: Theme.spaceXl
            spacing: Theme.spaceMd

            ColumnLayout {
                spacing: Theme.spaceXs
                Label {
                    text: "任务中心"
                    font.family: Theme.displayFont
                    font.pixelSize: Theme.fontHero
                    font.weight: Font.Bold
                    color: Theme.ink
                }
                Label {
                    text: "查看工具执行状态与产物；产物可直接重新打开"
                    font.family: Theme.bodyFont
                    font.pixelSize: Theme.fontMd
                    color: Theme.stoneDark
                }
            }

            Item { Layout.fillWidth: true }

            Row {
                spacing: 6
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 6
                    height: 6
                    radius: 3
                    color: app.tasks.runningCount > 0 ? Theme.clay : Theme.moss
                }
                Label {
                    anchors.verticalCenter: parent.verticalCenter
                    text: app.tasks.runningCount > 0
                          ? app.tasks.runningCount + " 个进行中 · 共 " + app.tasks.tasks.count + " 条"
                          : "共 " + app.tasks.tasks.count + " 条记录"
                    font.pixelSize: Theme.fontSm
                    color: app.tasks.runningCount > 0 ? Theme.clay : Theme.stoneDark
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.ruleStrong
        }

        ListView {
            visible: app.tasks.tasks.count > 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: Theme.spacePage
            Layout.rightMargin: Theme.spacePage
            Layout.topMargin: Theme.spaceLg
            Layout.bottomMargin: Theme.spaceLg
            clip: true
            spacing: 0
            model: app.tasks.tasks
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: TaskCard {
                width: ListView.view.width
                toolId: model.toolId
                status: model.status
                detail: model.detail
                artifactsJson: model.artifactsJson
            }
        }

        ColumnLayout {
            visible: app.tasks.tasks.count === 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 100
            spacing: Theme.spaceMd
            EmptyState {
                Layout.alignment: Qt.AlignHCenter
                glyph: "检查与修复"
                title: "还没有任务记录"
                hint: "在工具中心运行任意工具后，执行状态与产物会汇总到这里"
            }
        }
    }
}
