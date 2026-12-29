import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0

Rectangle {
    id: root
    height: 48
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
        anchors.leftMargin: Theme.spaceMd
        anchors.rightMargin: Theme.spaceMd
        spacing: Theme.spaceMd

        Rectangle {
            width: 28
            height: 28
            radius: 7
            color: Theme.accent
            Label {
                anchors.centerIn: parent
                text: "PDF"
                font.pixelSize: 9
                font.weight: Font.Bold
                color: "#ffffff"
            }
        }

        Label {
            text: "PDF Toolbox"
            font.pixelSize: Theme.fontLg
            font.weight: Font.DemiBold
            color: Theme.text
        }

        Rectangle {
            width: 1
            height: 20
            color: Theme.border
        }

        Label {
            Layout.fillWidth: true
            text: root.hasDocument ? root.docTitle : "未打开文档"
            font.pixelSize: Theme.fontSm
            color: root.hasDocument ? Theme.textSecondary : Theme.textMuted
            elide: Text.ElideRight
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
