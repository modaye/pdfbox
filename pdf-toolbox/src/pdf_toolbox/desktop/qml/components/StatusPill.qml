import QtQuick
import QtQuick.Controls
import Toolbox.UI 1.0

Row {
    id: root
    property string status: ""

    readonly property string label: status === "running" ? "进行中"
                                  : (status === "succeeded" ? "已完成"
                                  : (status === "failed" ? "失败" : status))
    readonly property color fg: status === "failed" ? Theme.rust
                                : (status === "running" ? Theme.clay : Theme.moss)

    spacing: 5

    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: 6
        height: 6
        radius: 3
        color: root.fg
    }
    Label {
        anchors.verticalCenter: parent.verticalCenter
        text: root.label
        font.pixelSize: Theme.fontXs
        font.weight: Font.Medium
        color: root.fg
    }
}
