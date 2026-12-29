import QtQuick
import QtQuick.Effects
import Toolbox.UI 1.0

Item {
    id: root
    property string source: ""
    property color color: Theme.textSecondary
    property int size: 18
    implicitWidth: size
    implicitHeight: size

    Image {
        id: img
        anchors.fill: parent
        source: root.source
        sourceSize: Qt.size(root.size * 2, root.size * 2)
        fillMode: Image.PreserveAspectFit
        smooth: true
        visible: false
    }
    MultiEffect {
        anchors.fill: parent
        source: img
        colorization: 1.0
        colorizationColor: root.color
    }
}
