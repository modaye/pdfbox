import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Pdf
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.canvas
    property bool sidePanelVisible: false
    property string sideTab: "search"

    PdfDocument {
        id: pdfDoc
        source: app.pdf.documentUrl
        onStatusChanged: {
            var err = status === PdfDocument.Ready ? ""
                      : "无法打开 PDF（status=" + status + "）"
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

        // ---- Reader toolbar ----
        Rectangle {
            Layout.fillWidth: true
            height: 48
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
                anchors.rightMargin: Theme.spaceSm
                spacing: Theme.spaceXs

                Label {
                    Layout.fillWidth: true
                    text: app.pdf.title || "未打开 PDF"
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    color: Theme.text
                    elide: Text.ElideRight
                }

                ToolButton {
                    text: "‹"
                    font.pixelSize: 20
                    implicitWidth: 30
                    implicitHeight: 30
                    enabled: app.pdf.currentPage > 0
                    onClicked: pdfView.goToPage(app.pdf.currentPage - 1)
                }
                Label {
                    Layout.preferredWidth: 48
                    horizontalAlignment: Text.AlignHCenter
                    text: (app.pdf.pageCount ? app.pdf.currentPage + 1 : 0) + " / " + app.pdf.pageCount
                    font.pixelSize: Theme.fontSm
                    color: Theme.textSecondary
                }
                ToolButton {
                    text: "›"
                    font.pixelSize: 20
                    implicitWidth: 30
                    implicitHeight: 30
                    enabled: app.pdf.currentPage < app.pdf.pageCount - 1
                    onClicked: pdfView.goToPage(app.pdf.currentPage + 1)
                }
                ComboBox {
                    id: zoomBox
                    Layout.preferredWidth: 88
                    font.pixelSize: Theme.fontXs
                    model: ["50%", "75%", "100%", "125%", "150%"]
                    currentIndex: 2
                    onActivated: pdfView.renderScale = parseInt(model[index], 10) / 100
                }
                ToolButton {
                    text: "搜索"
                    checkable: true
                    checked: root.sidePanelVisible
                    highlighted: checked
                    font.pixelSize: Theme.fontSm
                    onClicked: root.sidePanelVisible = !root.sidePanelVisible
                }
            }
        }

        // ---- Canvas + side panel ----
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: Theme.canvas

                PdfMultiPageView {
                    id: pdfView
                    anchors.fill: parent
                    document: pdfDoc
                    renderScale: 1.0
                    visible: pdfDoc.status === PdfDocument.Ready
                    onCurrentPageChanged: app.pdf.currentPage = currentPage
                }

                ColumnLayout {
                    anchors.centerIn: parent
                    visible: pdfDoc.status !== PdfDocument.Ready
                    spacing: Theme.spaceSm

                    EmptyState {
                        Layout.alignment: Qt.AlignHCenter
                        glyph: "文"
                        title: "还没有打开文档"
                        hint: "把 PDF 拖到窗口任意位置，或点击右上角「打开 PDF」"
                    }
                    Label {
                        Layout.alignment: Qt.AlignHCenter
                        visible: app.pdf.errorString.length > 0
                        text: app.pdf.errorString
                        font.pixelSize: Theme.fontXs
                        color: Theme.danger
                    }
                }
            }

            Rectangle {
                visible: root.sidePanelVisible
                Layout.preferredWidth: 264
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
                        id: sideTabBar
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
                                    placeholderText: "输入搜索文本后回车"
                                    font.pixelSize: Theme.fontSm
                                    onAccepted: pdfView.searchString = text
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: Theme.spaceXs
                                    Label {
                                        Layout.fillWidth: true
                                        text: pdfView.searchModel.count + " 处结果"
                                        font.pixelSize: Theme.fontXs
                                        color: Theme.textMuted
                                    }
                                    ToolButton {
                                        text: "‹"
                                        implicitWidth: 28
                                        implicitHeight: 28
                                        enabled: pdfView.searchModel.count > 0
                                        onClicked: pdfView.searchBack()
                                    }
                                    ToolButton {
                                        text: "›"
                                        implicitWidth: 28
                                        implicitHeight: 28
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
                                        height: 52
                                        padding: Theme.spaceSm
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
                                                text: (model.contextBefore || "") + "【" + searchField.text + "】" + (model.contextAfter || "")
                                                font.pixelSize: Theme.fontXs
                                                color: Theme.text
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
                                    height: 34
                                    padding: Theme.spaceSm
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
                            Label {
                                anchors.centerIn: parent
                                visible: bookmarkModel.count === 0
                                text: "此文档没有书签"
                                font.pixelSize: Theme.fontXs
                                color: Theme.textMuted
                            }
                        }
                    }
                }
            }
        }

        // ---- Thumbnail strip ----
        Rectangle {
            Layout.fillWidth: true
            height: 128
            color: Theme.surface

            Rectangle {
                anchors.top: parent.top
                width: parent.width
                height: 1
                color: Theme.border
            }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Theme.spaceMd
                anchors.rightMargin: Theme.spaceSm
                anchors.topMargin: Theme.spaceSm
                anchors.bottomMargin: Theme.spaceSm
                spacing: Theme.spaceSm

                Label {
                    Layout.preferredWidth: 32
                    Layout.alignment: Qt.AlignTop
                    Layout.topMargin: Theme.spaceXs
                    text: "页面"
                    font.pixelSize: Theme.fontXs
                    color: Theme.textMuted
                }

                ListView {
                    id: thumbs
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    orientation: ListView.Horizontal
                    clip: true
                    spacing: Theme.spaceSm
                    model: pdfDoc.pageCount
                    delegate: Rectangle {
                        width: 88
                        height: 104
                        radius: Theme.radiusMd
                        color: app.pdf.currentPage === index ? Theme.accentSoft : Theme.surfaceAlt
                        border.width: app.pdf.currentPage === index ? 2 : 1
                        border.color: app.pdf.currentPage === index ? Theme.accent : Theme.border

                        PdfPageImage {
                            anchors.top: parent.top
                            anchors.topMargin: 5
                            anchors.horizontalCenter: parent.horizontalCenter
                            document: pdfDoc
                            currentFrame: index
                            asynchronous: true
                            fillMode: Image.PreserveAspectFit
                            width: 72
                            height: 78
                            sourceSize.width: 144
                            sourceSize.height: 0
                        }
                        Label {
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 3
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: index + 1
                            font.pixelSize: 10
                            color: app.pdf.currentPage === index ? Theme.accent : Theme.textMuted
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: pdfView.goToPage(index)
                        }
                    }
                }
            }
        }
    }
}
