import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.bg

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.spaceXxl
            Layout.rightMargin: Theme.spaceXxl
            Layout.topMargin: Theme.spaceXl
            Layout.bottomMargin: Theme.spaceLg
            spacing: Theme.spaceMd

            ColumnLayout {
                spacing: Theme.spaceXxs
                Label {
                    text: "任务中心"
                    font.pixelSize: 22
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Label {
                    text: "查看工具执行状态与产物；产物可直接重新打开"
                    font.pixelSize: Theme.fontSm
                    color: Theme.textMuted
                }
            }

            Item { Layout.fillWidth: true }

            Rectangle {
                color: app.tasks.runningCount > 0 ? Theme.accentSoft : Theme.surface
                border.width: 1
                border.color: app.tasks.runningCount > 0 ? Theme.accentBorder : Theme.border
                radius: Theme.radiusPill
                implicitWidth: summaryLabel.implicitWidth + 24
                implicitHeight: 28
                Label {
                    id: summaryLabel
                    anchors.centerIn: parent
                    text: app.tasks.runningCount > 0
                          ? app.tasks.runningCount + " 个运行中 · 共 " + app.tasks.tasks.count + " 条"
                          : "共 " + app.tasks.tasks.count + " 条记录"
                    font.pixelSize: Theme.fontXs
                    color: app.tasks.runningCount > 0 ? Theme.accent : Theme.textSecondary
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.border
        }

        ListView {
            visible: app.tasks.tasks.count > 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: Theme.spaceXxl
            Layout.rightMargin: Theme.spaceXxl
            Layout.topMargin: Theme.spaceLg
            Layout.bottomMargin: Theme.spaceLg
            clip: true
            spacing: Theme.spaceSm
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
            Layout.topMargin: 120
            spacing: Theme.spaceMd
            EmptyState {
                Layout.alignment: Qt.AlignHCenter
                glyph: "任"
                title: "还没有任务记录"
                hint: "在工具中心运行任意工具后，执行状态与产物会汇总到这里"
            }
        }
    }
}
