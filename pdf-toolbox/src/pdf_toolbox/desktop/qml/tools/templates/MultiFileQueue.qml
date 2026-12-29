import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs 6.12
import Toolbox.UI 1.0
import "../../components"

Rectangle {
    id: root
    color: "transparent"

    property var fileItems: []

    function loadItems() {
        try {
            var raw = app.form.fieldValue("inputs")
            var parsed = raw ? JSON.parse(raw) : []
            fileItems = Array.isArray(parsed) ? parsed : []
        } catch (e) {
            fileItems = []
        }
    }

    function syncItems() {
        app.form.setField("inputs", JSON.stringify(fileItems))
    }

    function addUrls(urls) {
        var next = fileItems.slice(0)
        for (var i = 0; i < urls.length; i++) {
            var path = app.urlToLocal(urls[i])
            if (!path || !/\.pdf$/i.test(path)) continue
            var exists = false
            for (var j = 0; j < next.length; j++) {
                if (next[j].source && next[j].source.path === path) exists = true
            }
            if (!exists) next.push({"source": {"path": path}})
        }
        fileItems = next
        syncItems()
    }

    function setRange(index, value) {
        var next = fileItems.slice(0)
        var item = {"source": next[index].source}
        var normalized = String(value || "").trim()
        if (normalized) item.ranges = normalized
        next[index] = item
        fileItems = next
        syncItems()
    }

    function removeAt(index) {
        var next = fileItems.slice(0)
        next.splice(index, 1)
        fileItems = next
        syncItems()
    }

    function moveItem(index, delta) {
        var target = index + delta
        if (target < 0 || target >= fileItems.length) return
        var next = fileItems.slice(0)
        var temp = next[index]
        next[index] = next[target]
        next[target] = temp
        fileItems = next
        syncItems()
    }

    Component.onCompleted: loadItems()

    Connections {
        target: app.form
        function onParamsChanged() {
            if (app.form.toolId === "pdf.merge") root.loadItems()
        }
    }

    FileDialog {
        id: fileDialog
        title: "添加要合并的 PDF"
        fileMode: FileDialog.OpenFiles
        nameFilters: ["PDF 文件 (*.pdf)"]
        onAccepted: root.addUrls(selectedFiles)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spaceMd

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceSm

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label {
                    text: "合并顺序"
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Label {
                    text: "每个文件可单独设置页码范围；留空表示使用全部页面。可调整合并顺序。"
                    font.pixelSize: Theme.fontXs
                    color: Theme.textMuted
                }
            }
            Button {
                text: "添加 PDF"
                highlighted: true
                onClicked: fileDialog.open()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.max(136, Math.min(340, 100 * Math.max(1, root.fileItems.length) + 24))
            radius: Theme.radiusMd
            color: Theme.canvas
            border.width: 1
            border.color: Theme.border

            ListView {
                anchors.fill: parent
                anchors.margins: Theme.spaceSm
                clip: true
                spacing: Theme.spaceXs
                model: root.fileItems
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                delegate: Rectangle {
                    width: ListView.view.width
                    height: 88
                    radius: Theme.radiusSm
                    color: Theme.surface
                    border.width: 1
                    border.color: Theme.border

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.leftMargin: Theme.spaceSm
                        anchors.rightMargin: Theme.spaceXs
                        anchors.topMargin: Theme.spaceXs
                        anchors.bottomMargin: Theme.spaceXs
                        spacing: 2

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: Theme.spaceSm

                            Label {
                                text: index + 1 < 10 ? "0" + (index + 1) : String(index + 1)
                                font.pixelSize: Theme.fontXs
                                font.weight: Font.DemiBold
                                color: Theme.textMuted
                            }
                            Icon {
                                source: Qt.resolvedUrl("../../icons/file-text.svg")
                                color: Theme.danger
                                size: 18
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1
                                Label {
                                    Layout.fillWidth: true
                                    text: {
                                        var path = modelData.source.path
                                        return path.substring(Math.max(path.lastIndexOf("/"), path.lastIndexOf("\\\\")) + 1)
                                    }
                                    font.pixelSize: Theme.fontSm
                                    font.weight: Font.DemiBold
                                    color: Theme.text
                                    elide: Text.ElideMiddle
                                }
                                Label {
                                    Layout.fillWidth: true
                                    text: modelData.source.path
                                    font.pixelSize: Theme.fontXs
                                    color: Theme.textMuted
                                    elide: Text.ElideMiddle
                                }
                            }
                            ToolButton {
                                text: "↑"
                                enabled: index > 0
                                onClicked: root.moveItem(index, -1)
                            }
                            ToolButton {
                                text: "↓"
                                enabled: index < root.fileItems.length - 1
                                onClicked: root.moveItem(index, 1)
                            }
                            ToolButton {
                                text: "×"
                                onClicked: root.removeAt(index)
                            }
                        }

                        TextField {
                            Layout.fillWidth: true
                            Layout.leftMargin: 34
                            implicitHeight: 28
                            font.pixelSize: Theme.fontXs
                            leftPadding: 8
                            rightPadding: 8
                            topPadding: 3
                            bottomPadding: 3
                            placeholderText: "页码范围，例如 1-3,5；留空为全部"
                            text: modelData.ranges || ""
                            onEditingFinished: root.setRange(index, text)
                        }
                    }
                }
            }

            EmptyState {
                anchors.centerIn: parent
                visible: root.fileItems.length === 0
                glyph: "＋"
                title: "添加要合并的文件"
                hint: "至少需要两个 PDF。添加后可调整顺序，也可以移除不需要的文件。"
            }
        }

        Label {
            Layout.fillWidth: true
            text: root.fileItems.length + " 个文件 · " + (root.fileItems.length >= 2 ? "已满足合并条件" : "至少添加 2 个文件")
            font.pixelSize: Theme.fontXs
            color: root.fileItems.length >= 2 ? Theme.success : Theme.textMuted
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.border
        }

        SimpleForm {
            Layout.fillWidth: true
            Layout.fillHeight: true
            excludedPaths: ["inputs"]
        }
    }
}
