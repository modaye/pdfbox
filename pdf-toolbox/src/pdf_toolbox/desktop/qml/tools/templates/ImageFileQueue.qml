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
            spacing: Theme.spaceSm

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label {
                    text: "图片队列"
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Label {
                    text: "按列表顺序生成 PDF 页面；可一次添加多张图片，再调整顺序。"
                    font.pixelSize: Theme.fontXs
                    color: Theme.textMuted
                    wrapMode: Text.WordWrap
                }
            }

            Button {
                text: "添加图片"
                highlighted: true
                onClicked: fileDialog.open()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 150
            radius: Theme.radiusMd
            color: Theme.canvas
            border.width: 1
            border.color: Theme.border

            ListView {
                id: imageList
                anchors.fill: parent
                anchors.margins: Theme.spaceSm
                clip: true
                spacing: Theme.spaceXs
                model: root.imageItems
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                delegate: Rectangle {
                    width: ListView.view.width
                    height: 72
                    radius: Theme.radiusSm
                    color: Theme.surface
                    border.width: 1
                    border.color: Theme.border

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: Theme.spaceSm
                        anchors.rightMargin: Theme.spaceXs
                        spacing: Theme.spaceSm

                        Label {
                            text: index + 1 < 10 ? "0" + (index + 1) : String(index + 1)
                            font.pixelSize: Theme.fontXs
                            font.weight: Font.DemiBold
                            color: Theme.textMuted
                        }

                        Rectangle {
                            Layout.preferredWidth: 48
                            Layout.preferredHeight: 54
                            radius: Theme.radiusXs
                            color: Theme.surfaceAlt
                            border.width: 1
                            border.color: Theme.border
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
                                font.pixelSize: Theme.fontSm
                                font.weight: Font.DemiBold
                                color: Theme.text
                                elide: Text.ElideMiddle
                            }
                            Label {
                                Layout.fillWidth: true
                                text: String(modelData)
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
                            enabled: index < root.imageItems.length - 1
                            onClicked: root.moveItem(index, 1)
                        }
                        ToolButton {
                            text: "×"
                            onClicked: root.removeAt(index)
                        }
                    }
                }
            }

            EmptyState {
                anchors.centerIn: parent
                visible: root.imageItems.length === 0
                glyph: "图"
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
                color: root.imageItems.length > 0 ? Theme.success : Theme.textMuted
            }
            Button {
                text: "清空"
                flat: true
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
            color: Theme.border
        }

        SimpleForm {
            Layout.fillWidth: true
            Layout.fillHeight: true
            excludedPaths: ["images"]
        }
    }

    Component.onCompleted: loadItems()
}
