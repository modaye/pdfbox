import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0

Rectangle {
    id: root
    property string title: ""
    property string subtitle: ""
    property string icon: ""
    property int padding: Theme.spaceXl
    default property alias content: body.data
    property alias headerActions: actionRow.data

    color: Theme.surface
    radius: Theme.radiusLg
    border.width: 1
    border.color: Theme.border
    implicitHeight: layout.implicitHeight + padding * 2

    ColumnLayout {
        id: layout
        anchors.fill: parent
        anchors.margins: root.padding
        spacing: Theme.spaceMd

        RowLayout {
            visible: root.title.length > 0
            Layout.fillWidth: true
            spacing: Theme.spaceSm

            Rectangle {
                visible: root.icon.length > 0
                Layout.preferredWidth: 30
                Layout.preferredHeight: 30
                Layout.alignment: Qt.AlignVCenter
                radius: Theme.radiusMd
                color: Theme.accentSoft
                Icon {
                    anchors.centerIn: parent
                    source: root.icon
                    size: 16
                    color: Theme.accent
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label {
                    text: root.title
                    font.pixelSize: Theme.fontLg
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Label {
                    Layout.fillWidth: true
                    visible: root.subtitle.length > 0
                    text: root.subtitle
                    font.pixelSize: Theme.fontSm
                    color: Theme.textMuted
                    elide: Text.ElideRight
                }
            }
            RowLayout {
                id: actionRow
                spacing: Theme.spaceXs
            }
        }

        ColumnLayout {
            id: body
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.spaceSm
        }
    }
}
