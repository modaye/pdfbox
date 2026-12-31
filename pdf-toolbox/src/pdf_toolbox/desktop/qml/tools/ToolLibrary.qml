import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.paper
    clip: true

    property string activeCategory: "全部"
    property var filteredItems: []
    property int keyboardIndex: -1
    readonly property var categoryNames: ["全部", "页面与文件", "文本与转换", "压缩与优化", "检查与修复", "安全与权限", "表单", "OCR", "批注与标记", "元数据", "其他"]

    function focusSearch() { filterField.forceFocus() }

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
        keyboardIndex = -1
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.spaceXl
            Layout.rightMargin: Theme.spaceXl
            Layout.topMargin: Theme.spaceXl
            Layout.bottomMargin: Theme.spaceMd
            spacing: Theme.spaceMd

            RowLayout {
                Layout.fillWidth: true
                Label {
                    text: "工具库"
                    font.family: Theme.displayFont
                    font.pixelSize: 18
                    font.weight: Font.DemiBold
                    color: Theme.ink
                }
                Item { Layout.fillWidth: true }
                Label {
                    text: "Ctrl+K"
                    font.pixelSize: 10
                    color: Theme.stone
                }
                Label {
                    text: root.filteredItems.length + " 项"
                    font.pixelSize: Theme.fontXs
                    color: Theme.stoneDark
                }
            }

            SearchField {
                id: filterField
                Layout.fillWidth: true
                placeholderText: "搜索名称、用途或关键词"
                onTextChanged: root.rebuildFilter()
                Keys.onDownPressed: {
                    if (root.filteredItems.length > 0) {
                        list.currentIndex = 0
                        list.forceActiveFocus()
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spaceXs

                Flickable {
                    id: categoryFlick
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32
                    contentWidth: categoryRow.implicitWidth
                    contentHeight: height
                    clip: true
                    flickableDirection: Flickable.HorizontalFlick

                    Row {
                        id: categoryRow
                        height: 32
                        spacing: Theme.spaceMd

                        Repeater {
                            model: root.categoryNames
                            delegate: Item {
                                width: catLabel.implicitWidth
                                height: 32

                                Label {
                                    id: catLabel
                                    text: modelData
                                    font.pixelSize: Theme.fontXs
                                    font.weight: root.activeCategory === modelData ? Font.DemiBold : Font.Normal
                                    color: root.activeCategory === modelData ? Theme.clay : Theme.stoneDark
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Rectangle {
                                    visible: root.activeCategory === modelData
                                    anchors.bottom: parent.bottom
                                    width: parent.width
                                    height: 2
                                    color: Theme.clay
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        root.activeCategory = modelData
                                        root.rebuildFilter()
                                    }
                                }
                            }
                        }
                    }
                }

                ToolButton {
                    visible: categoryFlick.contentWidth > categoryFlick.width
                    Layout.preferredWidth: 22
                    Layout.preferredHeight: 30
                    text: "›"
                    font.pixelSize: 16
                    onClicked: categoryFlick.contentX = Math.min(
                        categoryFlick.contentX + 140,
                        categoryFlick.contentWidth - categoryFlick.width)
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.rule
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            topMargin: Theme.spaceSm
            bottomMargin: Theme.spaceSm
            spacing: 0
            model: root.filteredItems
            focus: true
            keyNavigationEnabled: true
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            Keys.onUpPressed: {
                if (currentIndex > 0) {
                    currentIndex--
                    app.selectTool(root.filteredItems[currentIndex].toolId)
                }
            }
            Keys.onDownPressed: {
                if (currentIndex < root.filteredItems.length - 1) {
                    currentIndex++
                    app.selectTool(root.filteredItems[currentIndex].toolId)
                }
            }
            Keys.onReturnPressed: {
                if (currentIndex >= 0 && currentIndex < root.filteredItems.length)
                    app.selectTool(root.filteredItems[currentIndex].toolId)
            }

            delegate: ToolListItem {
                width: ListView.view.width
                toolId: modelData.toolId
                title: modelData.title
                subtitle: modelData.description
                category: modelData.category
                risk: modelData.riskLevel
                selected: app.form.toolId === modelData.toolId
                onClicked: {
                    list.currentIndex = index
                    app.selectTool(modelData.toolId)
                }
            }

            EmptyState {
                anchors.centerIn: parent
                visible: list.count === 0
                glyph: "检查与修复"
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
