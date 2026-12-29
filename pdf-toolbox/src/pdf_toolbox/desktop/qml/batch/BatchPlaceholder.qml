import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.bg

    signal goToolsRequested()

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - Theme.spaceXxl * 2, 520)
        spacing: Theme.spaceLg

        EmptyState {
            Layout.alignment: Qt.AlignHCenter
            glyph: "批"
            title: "批处理工作区"
            hint: "队列、并发、失败恢复与批量产物管理将在 P4 阶段提供。当前可以先在工具中心逐个处理文件。"
        }

        Button {
            Layout.alignment: Qt.AlignHCenter
            text: "去工具中心"
            highlighted: true
            onClicked: root.goToolsRequested()
        }
    }
}
