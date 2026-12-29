import QtQuick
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

    property string activeCategory: "全部"
    property var filteredItems: []
    readonly property var categoryNames: ["全部", "页面与文件", "文本与转换", "压缩与优化", "检查与修复", "安全与权限", "表单", "OCR", "批注与标记", "元数据", "其他"]

    function rebuildFilter() {
        var q = String(filterField.text || "").trim().toLowerCase()
        var items = []
        for (var i = 0; i < app.catalog.rowCount(); i++) {
            var idx = app.catalog.index(i, 0)
            var title = app.catalog.data(idx, Qt.UserRole + 2) || ""
            var description = app.catalog.data(idx, Qt.UserRole + 3) || ""
            var toolId = app.catalog.data(idx, Qt.UserRole + 1) || ""
            var refs = app.catalog.data(idx, Qt.UserRole + 6) || ""
            var category = app.catalog.data(idx, Qt.UserRole + 4) || "其他"
            var risk = app.catalog.data(idx, Qt.UserRole + 5) || "low"
            var haystack = (title + " " + description + " " + toolId + " " + refs + " " + category).toLowerCase()
            if ((activeCategory === "全部" || category === activeCategory) && (!q || haystack.indexOf(q) >= 0)) {
                items.push({
                    "category": category,
                    "title": title,
                    "description": description,
                    "toolId": toolId,
                    "riskLevel": risk,
                    "catalogRefs": refs
                })
            }
        }
        filteredItems = items
    }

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
                    text: "工具库"
                    font.pixelSize: Theme.fontLg
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Item { Layout.fillWidth: true }
                Label {
                    text: root.filteredItems.length + " 项"
                    font.pixelSize: Theme.fontXs
                    color: Theme.textMuted
                }
            }

            SearchField {
                id: filterField
                Layout.fillWidth: true
                placeholderText: "搜索名称、用途或关键词"
                onTextChanged: root.rebuildFilter()
            }

            Flickable {
                Layout.fillWidth: true
                Layout.preferredHeight: 34
                contentWidth: categoryRow.implicitWidth
                contentHeight: height
                clip: true
                flickableDirection: Flickable.HorizontalFlick

                Row {
                    id: categoryRow
                    height: 30
                    spacing: Theme.spaceXs

                    Repeater {
                        model: root.categoryNames
                        delegate: Button {
                            text: modelData
                            flat: root.activeCategory !== modelData
                            highlighted: root.activeCategory === modelData
                            implicitHeight: 30
                            font.pixelSize: Theme.fontXs
                            padding: 9
                            onClicked: {
                                root.activeCategory = modelData
                                root.rebuildFilter()
                            }
                        }
                    }
                }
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
            topMargin: Theme.spaceSm
            bottomMargin: Theme.spaceSm
            leftMargin: Theme.spaceSm
            rightMargin: Theme.spaceSm
            spacing: 3
            model: root.filteredItems
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            delegate: ToolListItem {
                width: ListView.view.width - Theme.spaceSm
                toolId: modelData.toolId
                title: modelData.title
                subtitle: modelData.description
                category: modelData.category
                risk: modelData.riskLevel
                selected: app.form.toolId === modelData.toolId
                onClicked: app.selectTool(modelData.toolId)
            }

            EmptyState {
                anchors.centerIn: parent
                visible: list.count === 0
                glyph: "⌕"
                title: "没有找到匹配工具"
                hint: "换一个关键词，或切换上方分类。"
            }
        }

        Component.onCompleted: root.rebuildFilter()
    }

    Connections {
        target: app.catalog
        function onModelReset() { root.rebuildFilter() }
        function onRowsInserted() { root.rebuildFilter() }
        function onRowsRemoved() { root.rebuildFilter() }
    }
}
