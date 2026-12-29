import QtQuick
import QtQuick.Controls
import Toolbox.UI 1.0

Rectangle {
    id: root
    property string level: "low"
    property string text: Theme.riskLabel(level)

    color: Theme.riskSoftColor(level)
    radius: Theme.radiusPill
    implicitWidth: chip.implicitWidth + 14
    implicitHeight: 20

    Label {
        id: chip
        anchors.centerIn: parent
        text: root.text
        font.pixelSize: 10
        font.weight: Font.Medium
        color: Theme.riskColor(root.level)
    }
}
