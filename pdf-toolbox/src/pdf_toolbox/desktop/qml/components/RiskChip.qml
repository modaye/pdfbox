import QtQuick
import QtQuick.Controls
import Toolbox.UI 1.0

Rectangle {
    id: root
    property string level: "low"
    property bool compact: false

    readonly property color tone: Theme.riskColor(level)
    readonly property color softTone: Theme.riskSoftColor(level)

    visible: level === "medium" || level === "high" || level === "critical"
    implicitWidth: label.implicitWidth + (compact ? 12 : 16)
    implicitHeight: compact ? 19 : 22
    radius: Theme.radiusPill
    color: softTone

    Label {
        id: label
        anchors.centerIn: parent
        text: Theme.riskLabel(root.level)
        font.pixelSize: compact ? 9 : Theme.fontXs
        color: root.tone
    }
}
