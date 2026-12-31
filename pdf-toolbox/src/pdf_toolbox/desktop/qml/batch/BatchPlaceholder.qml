import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.paper

    signal goToolsRequested()

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - Theme.spacePage * 2, 520)
        spacing: Theme.spaceLg

        EmptyState {
            Layout.alignment: Qt.AlignHCenter
            glyph: "页面与文件"
            title: "批处理工作区"
            hint: "队列、并发、失败恢复与批量产物管理将在后续阶段提供。当前可以先在工具中心逐个处理文件。"
        }

        AppButton {
            Layout.alignment: Qt.AlignHCenter
            variant: "primary"
            text: "前往工具中心"
            onClicked: root.goToolsRequested()
        }
    }
}
