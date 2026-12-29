import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "."

ItemDelegate {
    id: root
    property string toolId: ""
    property string title: ""
    property string subtitle: ""
    property string risk: "low"
    property string glyph: "页"
    property bool selected: false

    width: ListView.view ? ListView.view.width : implicitWidth
    implicitHeight: 58
    leftPadding: Theme.spaceSm
    rightPadding: Theme.spaceSm
    topPadding: 6
    bottomPadding: 6
    hoverEnabled: true

    background: Rectangle {
        radius: Theme.radiusMd
        color: root.selected ? Theme.accentSoft : (root.hovered ? Theme.surfaceHover : "transparent")
        border.width: 1
        border.color: root.selected ? Theme.accentBorder : "transparent"
        Behavior on color { ColorAnimation { duration: 90 } }
    }

    contentItem: RowLayout {
        spacing: Theme.spaceSm

        Rectangle {
            Layout.preferredWidth: 32
            Layout.preferredHeight: 32
            Layout.alignment: Qt.AlignVCenter
            radius: Theme.radiusMd
            color: root.selected ? Theme.surface : Theme.surfaceAlt
            border.width: 1
            border.color: root.selected ? Theme.accentBorder : Theme.border
            Label {
                anchors.centerIn: parent
                text: root.glyph
                font.pixelSize: Theme.fontMd
                font.weight: Font.DemiBold
                color: root.selected ? Theme.accent : Theme.textSecondary
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 1
            Label {
                Layout.fillWidth: true
                text: root.title
                font.pixelSize: Theme.fontSm
                font.weight: Font.DemiBold
                color: Theme.text
                elide: Text.ElideRight
            }
            Label {
                Layout.fillWidth: true
                text: root.subtitle
                font.pixelSize: Theme.fontXs
                color: Theme.textMuted
                elide: Text.ElideRight
            }
        }

        RiskChip {
            visible: root.risk !== "low"
            level: root.risk
            Layout.alignment: Qt.AlignVCenter
        }
    }
}
