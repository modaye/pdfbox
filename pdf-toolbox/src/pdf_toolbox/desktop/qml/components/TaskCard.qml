import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "."

// A quiet task row separated by hairlines, not a boxed card.
Rectangle {
    id: root
    property string toolId: ""
    property string status: "running"
    property string detail: ""
    property string artifactsJson: "[]"
    property bool compact: false

    function displayTitle(id) {
        for (var i = 0; i < app.catalog.rowCount(); i++) {
            var idx = app.catalog.index(i, 0)
            if (app.catalog.data(idx, Qt.UserRole + 1) === id)
                return app.catalog.data(idx, Qt.UserRole + 2) || id
        }
        return id
    }

    readonly property color statusColor: root.status === "succeeded" ? Theme.moss
                                         : (root.status === "failed" ? Theme.rust : Theme.clay)

    color: "transparent"
    implicitHeight: content.implicitHeight + (compact ? Theme.spaceMd : Theme.spaceLg)

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: Theme.rule
    }

    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: compact ? Theme.spaceSm : Theme.spaceMd
        spacing: Theme.spaceXs

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceMd

            Rectangle {
                width: 8
                height: 8
                radius: 4
                Layout.alignment: Qt.AlignTop
                Layout.topMargin: 6
                color: root.statusColor
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label {
                    Layout.fillWidth: true
                    text: root.displayTitle(root.toolId)
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    color: Theme.ink
                    elide: Text.ElideRight
                }
                Label {
                    Layout.fillWidth: true
                    visible: root.detail.length > 0
                    text: root.detail
                    font.pixelSize: Theme.fontXs
                    color: Theme.stoneDark
                    wrapMode: Text.WordWrap
                    maximumLineCount: root.compact ? 1 : 3
                    elide: Text.ElideRight
                }
            }

            StatusPill { status: root.status; Layout.alignment: Qt.AlignTop }
        }

        Flow {
            id: artifactFlow
            Layout.fillWidth: true
            Layout.leftMargin: 20
            spacing: Theme.spaceLg
            visible: artifacts.length > 0
            property var artifacts: {
                try { return JSON.parse(root.artifactsJson || "[]") } catch (e) { return [] }
            }
            Repeater {
                model: artifactFlow.artifacts
                delegate: ToolButton {
                    text: "打开 " + modelData.name
                    font.pixelSize: Theme.fontXs
                    icon.source: Qt.resolvedUrl("../icons/file-text.svg")
                    icon.color: Theme.clay
                    icon.width: 14
                    icon.height: 14
                    onClicked: app.openDocument(modelData.path)
                }
            }
        }
    }
}
