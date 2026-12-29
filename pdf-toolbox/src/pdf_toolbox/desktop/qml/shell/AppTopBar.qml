import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    height: Theme.headerHeight
    color: Theme.surface

    property string docTitle: ""
    property bool hasDocument: false
    property int runningCount: 0

    signal pickFileRequested()
    signal openTasksRequested()

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: Theme.border
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Theme.spaceLg
        anchors.rightMargin: Theme.spaceLg
        spacing: Theme.spaceMd

        Rectangle {
            Layout.preferredWidth: 30
            Layout.preferredHeight: 30
            radius: 8
            color: Theme.accent
            Label {
                anchors.centerIn: parent
                text: "PDF"
                font.pixelSize: 9
                font.weight: Font.Bold
                color: "#FFFFFF"
            }
        }

        ColumnLayout {
            spacing: 0
            Label {
                text: "PDF Toolbox"
                font.pixelSize: Theme.fontMd
                font.weight: Font.DemiBold
                color: Theme.text
            }
            Label {
                text: "本地文档工作台"
                font.pixelSize: 10
                color: Theme.textMuted
            }
        }

        Rectangle {
            Layout.preferredWidth: 1
            Layout.preferredHeight: 24
            color: Theme.border
        }

        Label {
            Layout.fillWidth: true
            text: root.hasDocument ? root.docTitle : "欢迎使用 PDF Toolbox"
            font.pixelSize: Theme.fontSm
            color: root.hasDocument ? Theme.textSecondary : Theme.textMuted
            elide: Text.ElideMiddle
        }

        Button {
            visible: root.runningCount > 0
            flat: true
            text: root.runningCount + " 个任务运行中"
            onClicked: root.openTasksRequested()
        }

        Button {
            text: "打开 PDF"
            highlighted: true
            onClicked: root.pickFileRequested()
        }
    }
}
