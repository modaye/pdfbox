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
        radius: width / 2
        color: Theme.surfaceAlt
        border.width: 1
        border.color: Theme.border
        Label {
            anchors.centerIn: parent
            text: root.glyph
            font.pixelSize: 18
            font.weight: Font.DemiBold
            color: Theme.textMuted
        }
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        text: root.title
        font.pixelSize: Theme.fontSm
        font.weight: Font.DemiBold
        color: Theme.textSecondary
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: 240
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        text: root.hint
        font.pixelSize: Theme.fontXs
        color: Theme.textMuted
    }
}
