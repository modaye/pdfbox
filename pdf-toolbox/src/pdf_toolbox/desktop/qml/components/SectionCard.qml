import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0

// Editorial section: a rule, a display heading, and continuous content.
// No outer card border — hierarchy comes from typography and whitespace.
Rectangle {
    id: root
    property string title: ""
    property string subtitle: ""
    property string icon: ""
    property int padding: Theme.spaceLg
    default property alias content: body.data
    property alias headerActions: actionRow.data

    color: "transparent"
    implicitHeight: layout.implicitHeight

    Rectangle {
        anchors.top: parent.top
        width: parent.width
        height: 1
        color: Theme.ruleStrong
    }

    ColumnLayout {
        id: layout
        anchors.fill: parent
        anchors.topMargin: root.padding
        spacing: Theme.spaceMd

        RowLayout {
            visible: root.title.length > 0
            Layout.fillWidth: true
            spacing: Theme.spaceMd

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3

                Label {
                    text: root.title
                    font.family: Theme.displayFont
                    font.pixelSize: 18
                    font.weight: Font.DemiBold
                    color: Theme.ink
                }
                Label {
                    Layout.fillWidth: true
                    visible: root.subtitle.length > 0
                    text: root.subtitle
                    font.family: Theme.bodyFont
                    font.pixelSize: 12
                    color: Theme.stoneDark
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
