import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs 6.12
import Toolbox.UI 1.0
import "../../components"

Rectangle {
    id: root
    color: "transparent"

    property var imageItems: []

    function loadItems() {
        try {
            var raw = app.form.fieldValue("images")
            var parsed = raw ? JSON.parse(raw) : []
            imageItems = Array.isArray(parsed) ? parsed : []
        } catch (e) {
            imageItems = []
        }
    }

    function syncItems() {
        app.form.setField("images", JSON.stringify(imageItems))
    }

    function addUrls(urls) {
        var next = imageItems.slice(0)
        for (var i = 0; i < urls.length; i++) {
            var path = app.urlToLocal(urls[i])
            if (!path || !/\.(png|jpe?g|webp|bmp)$/i.test(path)) continue
            if (next.indexOf(path) < 0) next.push(path)
        }
        imageItems = next
        syncItems()
    }

    function removeAt(index) {
        var next = imageItems.slice(0)
        next.splice(index, 1)
        imageItems = next
        syncItems()
    }

    function moveItem(index, delta) {
        var target = index + delta
        if (target < 0 || target >= imageItems.length) return
        var next = imageItems.slice(0)
        var temp = next[index]
        next[index] = next[target]
        next[target] = temp
        imageItems = next
        syncItems()
    }

    FileDialog {
        id: fileDialog
        title: "添加图片"
        fileMode: FileDialog.OpenFiles
        nameFilters: ["图片文件 (*.png *.jpg *.jpeg *.webp *.bmp)"]
        onAccepted: root.addUrls(selectedFiles)
    }

    Connections {
        target: app.form
        function onParamsChanged() {
            if (app.form.toolId === "pdf.from_images") root.loadItems()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spaceMd

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceMd

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                Label {
                    text: "图片队列"
                    font.family: Theme.displayFont
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    color: Theme.ink
                }
                Label {
                    Layout.fillWidth: true
                    text: "按列表顺序生成 PDF 页面；可一次添加多张图片，再调整顺序。"
                    font.family: Theme.bodyFont
                    font.pixelSize: 12
                    color: Theme.stoneDark
                    wrapMode: Text.WordWrap
                }
            }

            AppButton {
                variant: "primary"
                text: "添加图片"
                onClicked: fileDialog.open()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 150
            color: Theme.canvas
            border.width: 1
            border.color: Theme.rule

            ListView {
                id: imageList
                anchors.fill: parent
                anchors.margins: Theme.spaceSm
                clip: true
                spacing: 0
                model: root.imageItems
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                delegate: Rectangle {
                    width: ListView.view.width
                    height: 72
                    color: Theme.surface
                    border.width: 1
                    border.color: Theme.rule

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: Theme.spaceMd
                        anchors.rightMargin: Theme.spaceSm
                        spacing: Theme.spaceMd

                        Label {
                            text: String(index + 1)
                            font.family: Theme.displayFont
                            font.pixelSize: Theme.fontMd
                            font.weight: Font.Bold
                            color: Theme.clay
                        }

                        Rectangle {
                            Layout.preferredWidth: 44
                            Layout.preferredHeight: 50
                            radius: Theme.radiusXs
                            color: Theme.surfaceAlt
                            border.width: 1
                            border.color: Theme.rule
                            clip: true

                            Image {
                                anchors.fill: parent
                                anchors.margins: 2
                                source: app.localFileUrl(modelData)
                                fillMode: Image.PreserveAspectFit
                                asynchronous: true
                                cache: true
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Label {
                                Layout.fillWidth: true
                                text: {
                                    var path = String(modelData)
                                    return path.substring(Math.max(path.lastIndexOf("/"), path.lastIndexOf("\\")) + 1)
                                }
                                font.pixelSize: Theme.fontMd
                                font.weight: Font.DemiBold
                                color: Theme.ink
                                elide: Text.ElideMiddle
                            }
                            Label {
                                Layout.fillWidth: true
                                text: String(modelData)
                                font.pixelSize: Theme.fontXs
                                color: Theme.stoneDark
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
                            enabled: index < root.imageItems.length - 1
                            onClicked: root.moveItem(index, 1)
                        }
                        ToolButton {
                            icon.source: Qt.resolvedUrl("../../icons/close.svg")
                            icon.color: Theme.stoneDark
                            icon.width: 14
                            icon.height: 14
                            onClicked: root.removeAt(index)
                        }
                    }
                }
            }

            EmptyState {
                anchors.centerIn: parent
                visible: root.imageItems.length === 0
                glyph: "文本与转换"
                title: "添加要转换的图片"
                hint: "支持 PNG、JPG、WebP 和 BMP。图片顺序就是最终 PDF 的页面顺序。"
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Label {
                Layout.fillWidth: true
                text: root.imageItems.length + " 张图片"
                font.pixelSize: Theme.fontXs
                color: root.imageItems.length > 0 ? Theme.moss : Theme.stoneDark
            }
            AppButton {
                variant: "quiet"
                text: "清空"
                enabled: root.imageItems.length > 0
                onClicked: {
                    root.imageItems = []
                    root.syncItems()
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.ruleStrong
        }

        SimpleForm {
            Layout.fillWidth: true
            Layout.fillHeight: true
            excludedPaths: ["images"]
        }
    }

    Component.onCompleted: loadItems()
}
