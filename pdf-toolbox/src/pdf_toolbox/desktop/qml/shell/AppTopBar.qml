import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    height: Theme.headerHeight
    color: Theme.paper

    property string docTitle: ""
    property bool hasDocument: false
    property int runningCount: 0

    signal pickFileRequested()
    signal openTasksRequested()

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: Theme.rule
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Theme.spaceXl
        anchors.rightMargin: Theme.spaceXl
        spacing: Theme.spaceLg

        // Brand mark — a clay seal beside a typographic wordmark
        Rectangle {
            Layout.preferredWidth: 30
            Layout.preferredHeight: 30
            radius: Theme.radiusSm
            color: Theme.clay
            Icon {
                anchors.centerIn: parent
                source: Qt.resolvedUrl("../icons/file-text.svg")
                size: 17
                color: Theme.surface
            }
        }

        ColumnLayout {
            spacing: 0
            Label {
                text: "PDF Toolbox"
                font.family: Theme.displayFont
                font.pixelSize: 16
                font.weight: Font.Bold
                color: Theme.ink
            }
            Label {
                text: "本地文档工作台"
                font.pixelSize: 10
                color: Theme.stoneDark
            }
        }

        Rectangle {
            Layout.preferredWidth: 1
            Layout.preferredHeight: 26
            color: Theme.ruleStrong
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 1
            Label {
                Layout.fillWidth: true
                text: root.hasDocument ? root.docTitle : "打开或拖入 PDF，所有处理都在本机完成"
                font.family: root.hasDocument ? Theme.uiFont : Theme.bodyFont
                font.pixelSize: Theme.fontMd
                font.weight: root.hasDocument ? Font.Medium : Font.Normal
                color: root.hasDocument ? Theme.inkSecondary : Theme.stoneDark
                elide: Text.ElideMiddle
            }
            Label {
                visible: root.hasDocument && app.pdf.pageCount > 0
                text: app.pdf.pageCount + " 页 · 本地文件"
                font.pixelSize: 10
                color: Theme.stone
            }
        }

        AppButton {
            visible: root.runningCount > 0
            variant: "quiet"
            text: root.runningCount + " 个任务进行中"
            onClicked: root.openTasksRequested()
        }

        AppButton {
            variant: "primary"
            text: "打开 PDF"
            onClicked: root.pickFileRequested()
        }
    }
}
