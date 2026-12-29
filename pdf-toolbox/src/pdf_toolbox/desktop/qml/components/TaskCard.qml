import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "."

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

    readonly property color statusColor: {
        if (root.status === "succeeded") return Theme.success
        if (root.status === "failed") return Theme.danger
        return Theme.accent
    }
    readonly property color statusSoft: {
        if (root.status === "succeeded") return Theme.successSoft
        if (root.status === "failed") return Theme.dangerSoft
        return Theme.accentSoft
    }

    color: Theme.surfaceAlt
    radius: Theme.radiusMd
    border.width: 1
    border.color: Theme.border
    implicitHeight: content.implicitHeight + (compact ? Theme.spaceSm : Theme.spaceMd) * 2

    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: compact ? Theme.spaceSm : Theme.spaceMd
        spacing: Theme.spaceXs

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceSm

            Rectangle {
                Layout.preferredWidth: 30
                Layout.preferredHeight: 30
                Layout.alignment: Qt.AlignTop
                radius: Theme.radiusMd
                color: root.statusSoft
                Icon {
                    anchors.centerIn: parent
                    source: root.status === "failed"
                            ? Qt.resolvedUrl("../icons/inspect.svg")
                            : (root.status === "succeeded"
                               ? Qt.resolvedUrl("../icons/check-circle.svg")
                               : Qt.resolvedUrl("../icons/clock.svg"))
                    size: 15
                    color: root.statusColor
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1
                Label {
                    Layout.fillWidth: true
                    text: root.displayTitle(root.toolId)
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    color: Theme.text
                    elide: Text.ElideRight
                }
                Label {
                    Layout.fillWidth: true
                    visible: root.detail.length > 0
                    text: root.detail
                    font.pixelSize: Theme.fontXs
                    color: Theme.textMuted
                    wrapMode: Text.WordWrap
                    maximumLineCount: root.compact ? 2 : 4
                    elide: Text.ElideRight
                }
            }

            StatusPill {
                status: root.status
                Layout.alignment: Qt.AlignTop
            }
        }

        Flow {
            id: artifactFlow
            Layout.fillWidth: true
            Layout.leftMargin: 38
            spacing: Theme.spaceXs
            visible: artifacts.length > 0
            property var artifacts: {
                try {
                    return JSON.parse(root.artifactsJson || "[]")
                } catch (e) {
                    return []
                }
            }
            Repeater {
                model: artifactFlow.artifacts
                delegate: Button {
                    text: "打开 " + modelData.name
                    flat: true
                    font.pixelSize: Theme.fontXs
                    onClicked: app.openDocument(modelData.path)
                }
            }
        }
    }
}
