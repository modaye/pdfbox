import QtQuick
import QtQuick.Controls
import Toolbox.UI 1.0

Row {
    id: root
    property string level: "low"
    property bool compact: false

    readonly property color tone: Theme.riskColor(level)

    visible: level === "medium" || level === "high" || level === "critical"
    spacing: 5

    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: 6
        height: 6
        radius: 3
        color: root.tone
    }
    Label {
        anchors.verticalCenter: parent.verticalCenter
        text: Theme.riskLabel(root.level)
        font.pixelSize: compact ? 10 : Theme.fontXs
        color: root.tone
    }
}
