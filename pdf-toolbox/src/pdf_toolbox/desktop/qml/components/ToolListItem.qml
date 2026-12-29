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
    property string category: ""
    property string risk: "low"
    property bool selected: false

    width: ListView.view ? ListView.view.width : implicitWidth
    implicitHeight: 68
    leftPadding: Theme.spaceSm
    rightPadding: Theme.spaceSm
    topPadding: 7
    bottomPadding: 7
    hoverEnabled: true

    background: Rectangle {
        radius: Theme.radiusMd
        color: root.selected ? Theme.accentSoft : (root.hovered ? Theme.surfaceHover : "transparent")
        border.width: root.selected ? 1 : 0
        border.color: root.selected ? Theme.accentBorder : "transparent"
        Behavior on color { ColorAnimation { duration: 100 } }
    }

    contentItem: RowLayout {
        spacing: Theme.spaceSm

        Rectangle {
            Layout.preferredWidth: 34
            Layout.preferredHeight: 34
            Layout.alignment: Qt.AlignVCenter
            radius: Theme.radiusMd
            color: root.selected ? Theme.surface : Theme.surfaceAlt
            border.width: 1
            border.color: Theme.border

            Label {
                anchors.centerIn: parent
                text: Theme.categoryGlyph(root.category)
                font.pixelSize: Theme.fontMd
                font.weight: Font.DemiBold
                color: root.selected ? Theme.accent : Theme.textSecondary
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2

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
                maximumLineCount: 1
            }

            Label {
                visible: root.selected
                text: root.category
                font.pixelSize: 9
                color: Theme.accent
            }
        }

        RiskChip {
            visible: root.risk === "high" || root.risk === "critical" || root.risk === "medium"
            level: root.risk
            compact: true
            Layout.alignment: Qt.AlignVCenter
        }

        Label {
            visible: root.selected
            text: "›"
            font.pixelSize: 19
            color: Theme.accent
        }
    }
}
