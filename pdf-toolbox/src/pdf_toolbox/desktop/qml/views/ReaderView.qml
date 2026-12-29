import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Pdf
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.canvas

    property bool thumbnailsVisible: true
    property bool sidePanelVisible: false
    property string sideTab: "search"

    PdfDocument {
        id: pdfDoc
        source: app.pdf.documentUrl
        onStatusChanged: {
            var err = status === PdfDocument.Error ? "无法读取此 PDF 文件" : ""
            app.pdf.setNativeStatus(status, pageCount, title || "", author || "", err)
        }
        onPageCountChanged: app.pdf.setNativeStatus(status, pageCount, title || "", author || "", "")
    }

    PdfBookmarkModel {
        id: bookmarkModel
        document: pdfDoc
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 52
            color: Theme.surface

            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: 1
                color: Theme.border
            }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Theme.spaceMd
                anchors.rightMargin: Theme.spaceMd
                spacing: Theme.spaceXs

                ToolButton {
                    text: "☷"
                    checkable: true
                    checked: root.thumbnailsVisible
                    highlighted: checked
                    ToolTip.visible: hovered
                    ToolTip.text: "显示或隐藏页面导航"
                    onClicked: root.thumbnailsVisible = !root.thumbnailsVisible
                }

                Label {
                    Layout.fillWidth: true
                    text: app.pdf.title || "未打开 PDF"
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    color: Theme.text
                    elide: Text.ElideMiddle
                }

                ToolButton {
                    text: "‹"
                    enabled: app.pdf.pageCount > 0 && app.pdf.currentPage > 0
                    onClicked: pdfView.goToPage(app.pdf.currentPage - 1)
                }

                Label {
                    text: (app.pdf.pageCount > 0 ? app.pdf.currentPage + 1 : 0) + " / " + app.pdf.pageCount
                    font.pixelSize: Theme.fontSm
                    color: Theme.textSecondary
                }

                ToolButton {
                    text: "›"
                    enabled: app.pdf.pageCount > 0 && app.pdf.currentPage < app.pdf.pageCount - 1
                    onClicked: pdfView.goToPage(app.pdf.currentPage + 1)
                }

                ComboBox {
                    id: zoomBox
                    Layout.preferredWidth: 88
                    implicitHeight: 34
                    font.pixelSize: Theme.fontXs
                    model: ["50%", "75%", "100%", "125%", "150%", "200%"]
                    currentIndex: 2
                    onActivated: pdfView.renderScale = parseInt(model[index], 10) / 100
                }

                ToolButton {
                    text: "查找与书签"
                    checkable: true
                    checked: root.sidePanelVisible
                    highlighted: checked
                    onClicked: root.sidePanelVisible = !root.sidePanelVisible
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                visible: root.thumbnailsVisible
                Layout.preferredWidth: 164
                Layout.minimumWidth: 148
                Layout.maximumWidth: 188
                Layout.fillHeight: true
                color: Theme.surface

                Rectangle {
                    anchors.right: parent.right
                    width: 1
                    height: parent.height
                    color: Theme.border
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Theme.spaceSm
                    spacing: Theme.spaceSm

                    RowLayout {
                        Layout.fillWidth: true
                        Label {
                            text: "页面"
                            font.pixelSize: Theme.fontSm
                            font.weight: Font.DemiBold
                            color: Theme.text
                        }
                        Item { Layout.fillWidth: true }
                        Label {
                            text: app.pdf.pageCount
                            font.pixelSize: Theme.fontXs
                            color: Theme.textMuted
                        }
                    }

                    ListView {
                        id: thumbs
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: Theme.spaceSm
                        model: pdfDoc.status === PdfDocument.Ready ? pdfDoc.pageCount : 0
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        delegate: Rectangle {
                            width: ListView.view.width - Theme.spaceSm
                            height: 148
                            radius: Theme.radiusMd
                            color: app.pdf.currentPage === index ? Theme.accentSoft : Theme.surfaceAlt
                            border.width: app.pdf.currentPage === index ? 2 : 1
                            border.color: app.pdf.currentPage === index ? Theme.accent : Theme.border

                            PdfPageImage {
                                anchors.top: parent.top
                                anchors.topMargin: 7
                                anchors.horizontalCenter: parent.horizontalCenter
                                document: pdfDoc
                                currentFrame: index
                                asynchronous: true
                                fillMode: Image.PreserveAspectFit
                                width: 94
                                height: 112
                                sourceSize.width: 188
                                sourceSize.height: 224
                            }

                            Label {
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 5
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: "第 " + (index + 1) + " 页"
                                font.pixelSize: Theme.fontXs
                                color: app.pdf.currentPage === index ? Theme.accent : Theme.textMuted
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: pdfView.goToPage(index)
                            }
                        }

                        EmptyState {
                            anchors.centerIn: parent
                            visible: pdfDoc.status !== PdfDocument.Ready
                            glyph: "PDF"
                            title: "暂无页面"
                            hint: "打开文档后显示页面缩略图"
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: Theme.canvas

                PdfMultiPageView {
                    id: pdfView
                    anchors.fill: parent
                    anchors.margins: Theme.spaceMd
                    document: pdfDoc
                    renderScale: 1.0
                    visible: pdfDoc.status === PdfDocument.Ready
                    onCurrentPageChanged: {
                        app.pdf.currentPage = currentPage
                        Qt.callLater(function() {
                            if (root.thumbnailsVisible)
                                thumbs.positionViewAtIndex(currentPage, ListView.Contain)
                        })
                    }
                }

                EmptyState {
                    anchors.centerIn: parent
                    visible: pdfDoc.status !== PdfDocument.Ready
                    glyph: "PDF"
                    title: app.pdf.errorString.length > 0 ? "文档无法打开" : "还没有打开文档"
                    hint: app.pdf.errorString.length > 0
                          ? app.pdf.errorString
                          : "从工作台打开 PDF，或将文件拖入窗口"
                }
            }

            Rectangle {
                visible: root.sidePanelVisible
                Layout.preferredWidth: 292
                Layout.minimumWidth: 260
                Layout.maximumWidth: 340
                Layout.fillHeight: true
                color: Theme.surface

                Rectangle {
                    anchors.left: parent.left
                    width: 1
                    height: parent.height
                    color: Theme.border
                }

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 0

                    TabBar {
                        Layout.fillWidth: true
                        TabButton { text: "搜索"; onClicked: root.sideTab = "search" }
                        TabButton { text: "书签"; onClicked: root.sideTab = "bookmarks" }
                    }

                    StackLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        currentIndex: root.sideTab === "search" ? 0 : 1

                        Item {
                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: Theme.spaceMd
                                spacing: Theme.spaceSm

                                SearchField {
                                    id: searchField
                                    Layout.fillWidth: true
                                    placeholderText: "搜索文档内容"
                                    onAccepted: pdfView.searchString = text
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Label {
                                        Layout.fillWidth: true
                                        text: pdfView.searchModel.count + " 处结果"
                                        font.pixelSize: Theme.fontXs
                                        color: Theme.textMuted
                                    }
                                    ToolButton {
                                        text: "‹"
                                        enabled: pdfView.searchModel.count > 0
                                        onClicked: pdfView.searchBack()
                                    }
                                    ToolButton {
                                        text: "›"
                                        enabled: pdfView.searchModel.count > 0
                                        onClicked: pdfView.searchForward()
                                    }
                                }

                                ListView {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    clip: true
                                    spacing: Theme.spaceXs
                                    model: pdfView.searchModel
                                    delegate: ItemDelegate {
                                        width: ListView.view.width
                                        height: 56
                                        onClicked: {
                                            pdfView.searchModel.currentResult = index
                                            pdfView.goToPage(model.page)
                                        }
                                        contentItem: ColumnLayout {
                                            spacing: 2
                                            Label {
                                                text: "第 " + (model.page + 1) + " 页"
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.DemiBold
                                                color: Theme.accent
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: (model.contextBefore || "") + "「" + searchField.text + "」" + (model.contextAfter || "")
                                                font.pixelSize: Theme.fontXs
                                                color: Theme.textSecondary
                                                elide: Text.ElideRight
                                                maximumLineCount: 1
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        Item {
                            ListView {
                                anchors.fill: parent
                                anchors.margins: Theme.spaceSm
                                clip: true
                                model: bookmarkModel
                                delegate: ItemDelegate {
                                    width: ListView.view.width
                                    height: 38
                                    onClicked: pdfView.goToPage(model.page)
                                    contentItem: Label {
                                        leftPadding: (model.level || 0) * 12
                                        text: model.title
                                        font.pixelSize: Theme.fontSm
                                        color: Theme.text
                                        elide: Text.ElideRight
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                            }
                            EmptyState {
                                anchors.centerIn: parent
                                visible: bookmarkModel.count === 0
                                glyph: "书"
                                title: "此文档没有书签"
                                hint: "文档包含书签时，会显示在这里。"
                            }
                        }
                    }
                }
            }
        }
    }
}
