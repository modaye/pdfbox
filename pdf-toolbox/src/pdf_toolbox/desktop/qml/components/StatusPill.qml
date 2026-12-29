import QtQuick
import QtQuick.Controls
import Toolbox.UI 1.0

Rectangle {
    id: root
    property string status: ""

    readonly property string label: status === "running" ? "运行中"
                                  : (status === "succeeded" ? "已完成"
                                  : (status === "failed" ? "失败" : status))
    readonly property color fg: status === "failed" ? Theme.danger
                                : (status === "running" ? Theme.accent : Theme.success)
    readonly property color bg: status === "failed" ? Theme.dangerSoft
                                : (status === "running" ? Theme.accentSoft : Theme.successSoft)

    color: bg
    radius: Theme.radiusPill
    implicitWidth: pill.implicitWidth + 14
    implicitHeight: 20

    Label {
        id: pill
        anchors.centerIn: parent
        text: root.label
        font.pixelSize: 10
        font.weight: Font.Medium
        color: root.fg
    }
}
