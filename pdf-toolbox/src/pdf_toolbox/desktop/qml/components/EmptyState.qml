import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0

ColumnLayout {
    id: root
    property string glyph: ""
    property string title: ""
    property string hint: ""
    spacing: Theme.spaceSm

    Rectangle {
        Layout.alignment: Qt.AlignHCenter
        width: 44
        height: 44
        radius: Theme.radiusSm
        color: Theme.surfaceAlt
        Icon {
            anchors.centerIn: parent
            source: Qt.resolvedUrl("../icons/" + Theme.categoryIcon(root.glyph))
            size: 22
            color: Theme.stone
        }
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        text: root.title
        font.family: Theme.displayFont
        font.pixelSize: Theme.fontMd
        font.weight: Font.DemiBold
        color: Theme.inkSecondary
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: 280
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: root.hint
        font.family: Theme.bodyFont
        font.pixelSize: Theme.fontSm
        color: Theme.stoneDark
    }
}
