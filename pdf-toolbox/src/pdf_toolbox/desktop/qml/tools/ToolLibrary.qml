import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.surface
    radius: Theme.radiusLg
    border.width: 1
    border.color: Theme.border
    clip: true

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.spaceLg
            Layout.rightMargin: Theme.spaceLg
            Layout.topMargin: Theme.spaceLg
            Layout.bottomMargin: Theme.spaceMd
            spacing: Theme.spaceSm

            RowLayout {
                Layout.fillWidth: true
                Label {
                    text: "工具"
                    font.pixelSize: 18
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Item { Layout.fillWidth: true }
                Rectangle {
                    color: Theme.surfaceAlt
                    border.width: 1
                    border.color: Theme.border
                    radius: Theme.radiusPill
                    implicitWidth: countLabel.implicitWidth + 16
                    implicitHeight: 24
                    Label {
                        id: countLabel
                        anchors.centerIn: parent
                        text: list.count + " 项"
                        font.pixelSize: Theme.fontXs
                        color: Theme.textSecondary
                    }
                }
            }

            SearchField {
                id: filterField
                Layout.fillWidth: true
                placeholderText: "搜索工具名称或用途"
                font.pixelSize: Theme.fontSm
                implicitHeight: 38
                topPadding: 6
                bottomPadding: 6
                onTextChanged: root.applyFilter(text)
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.border
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            topMargin: Theme.spaceXs
            bottomMargin: Theme.spaceSm
            spacing: 2
            model: app.catalog
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            section.property: "category"
            section.delegate: Item {
                width: ListView.view.width
                height: 30
                Label {
                    anchors.left: parent.left
                    anchors.leftMargin: Theme.spaceMd
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: Theme.spaceXs
                    text: section
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.DemiBold
                    color: Theme.textMuted
                }
            }
            delegate: ToolListItem {
                width: ListView.view.width - Theme.spaceSm * 2
                x: Theme.spaceSm
                toolId: model.toolId
                title: model.title
                subtitle: model.description
                risk: model.riskLevel
                glyph: Theme.categoryGlyph(model.category)
                selected: app.form.toolId === model.toolId
                onClicked: app.selectTool(model.toolId)
            }
        }
    }

    function applyFilter(query) {
        var q = String(query || "").trim().toLowerCase()
        if (q.length === 0) {
            list.model = app.catalog
            return
        }
        var items = []
        for (var i = 0; i < app.catalog.rowCount(); i++) {
            var idx = app.catalog.index(i, 0)
            var title = app.catalog.data(idx, Qt.UserRole + 2) || ""
            var description = app.catalog.data(idx, Qt.UserRole + 3) || ""
            var toolId = app.catalog.data(idx, Qt.UserRole + 1) || ""
            var refs = app.catalog.data(idx, Qt.UserRole + 6) || ""
            if ((title + " " + description + " " + toolId + " " + refs).toLowerCase().indexOf(q) >= 0) {
                items.push({
                    "category": app.catalog.data(idx, Qt.UserRole + 4),
                    "title": title,
                    "description": description,
                    "toolId": toolId,
                    "riskLevel": app.catalog.data(idx, Qt.UserRole + 5),
                    "catalogRefs": refs
                })
            }
        }
        list.model = items
    }
}
