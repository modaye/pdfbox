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
    property int zoomIndex: 2
    readonly property var zoomLevels: [50, 75, 100, 125, 150, 200]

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

    Connections {
        target: app.pdf
        function onCurrentPageChanged() {
            if (!pageInput.activeFocus && app.pdf.pageCount > 0)
                pageInput.text = String(app.pdf.currentPage + 1)
        }
    }

    function applyZoom(index) {
        zoomIndex = Math.max(0, Math.min(zoomLevels.length - 1, index))
        pdfView.renderScale = zoomLevels[zoomIndex] / 100
    }

    function jumpToPage(pageNumber) {
        if (pdfDoc.status !== PdfDocument.Ready || pdfDoc.pageCount === 0) return
        var target = Math.max(0, Math.min(pdfDoc.pageCount - 1, pageNumber - 1))
        pdfView.goToPage(target)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 52
            color: Theme.paper

            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: 1
                color: Theme.rule
            }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Theme.spaceMd
                anchors.rightMargin: Theme.spaceMd
                spacing: Theme.spaceSm

                ToolButton {
                    text: "☷"
                    checkable: true
                    checked: root.thumbnailsVisible
                    font.pixelSize: 16
                    ToolTip.visible: hovered
                    ToolTip.text: "显示或隐藏页面导航"
                    onClicked: root.thumbnailsVisible = !root.thumbnailsVisible
                }

                Label {
                    Layout.fillWidth: true
                    Layout.maximumWidth: 420
                    text: app.pdf.title || "未打开 PDF"
                    font.family: Theme.displayFont
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                    color: Theme.ink
                    elide: Text.ElideMiddle
                }

                Item { Layout.fillWidth: true }

                ToolButton {
                    text: "‹"
                    font.pixelSize: 18
                    enabled: app.pdf.pageCount > 0 && app.pdf.currentPage > 0
                    onClicked: pdfView.goToPage(app.pdf.currentPage - 1)
                }

                TextField {
                    id: pageInput
                    Layout.preferredWidth: 46
                    implicitHeight: 30
                    horizontalAlignment: Text.AlignHCenter
                    leftPadding: 4
                    rightPadding: 4
                    topPadding: 4
                    bottomPadding: 4
                    font.pixelSize: Theme.fontSm
                    color: Theme.ink
                    enabled: app.pdf.pageCount > 0
                    text: app.pdf.pageCount > 0 ? String(app.pdf.currentPage + 1) : "0"
                    validator: IntValidator { bottom: 1; top: Math.max(1, app.pdf.pageCount) }
                    onEditingFinished: {
                        var n = parseInt(text, 10)
                        if (!isNaN(n)) jumpToPage(n)
                        else text = String(app.pdf.currentPage + 1)
                    }
                    background: Rectangle {
                        radius: Theme.radiusXs
                        color: Theme.surface
                        border.width: pageInput.activeFocus ? 1.5 : 1
                        border.color: pageInput.activeFocus ? Theme.clay : Theme.ruleStrong
                    }
                }

                Label {
                    text: "/ " + app.pdf.pageCount
                    font.pixelSize: Theme.fontSm
                    color: Theme.stoneDark
                }

                ToolButton {
                    text: "›"
                    font.pixelSize: 18
                    enabled: app.pdf.pageCount > 0 && app.pdf.currentPage < app.pdf.pageCount - 1
                    onClicked: pdfView.goToPage(app.pdf.currentPage + 1)
                }

                Rectangle {
                    Layout.preferredWidth: 1
                    Layout.preferredHeight: 20
                    color: Theme.ruleStrong
                }

                ToolButton {
                    text: "−"
                    font.pixelSize: 16
                    enabled: root.zoomIndex > 0
                    onClicked: root.applyZoom(root.zoomIndex - 1)
                }

                ComboBox {
                    id: zoomBox
                    Layout.preferredWidth: 76
                    implicitHeight: 30
                    font.pixelSize: Theme.fontXs
                    model: ["50%", "75%", "100%", "125%", "150%", "200%"]
                    currentIndex: root.zoomIndex
                    onActivated: root.applyZoom(index)
                    background: Rectangle {
                        radius: Theme.radiusXs
                        color: Theme.surface
                        border.width: 1
                        border.color: Theme.ruleStrong
                    }
                }

                ToolButton {
                    text: "+"
                    font.pixelSize: 16
                    enabled: root.zoomIndex < root.zoomLevels.length - 1
                    onClicked: root.applyZoom(root.zoomIndex + 1)
                }

                AppButton {
                    variant: "quiet"
                    text: "查找与书签"
                    buttonHeight: 32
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
                Layout.preferredWidth: 156
                Layout.minimumWidth: 140
                Layout.maximumWidth: 180
                Layout.fillHeight: true
                color: Theme.paper

                Rectangle {
                    anchors.right: parent.right
                    width: 1
                    height: parent.height
                    color: Theme.rule
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Theme.spaceSm
                    spacing: Theme.spaceSm

                    RowLayout {
                        Layout.fillWidth: true
                        Label {
                            text: "页面"
                            font.family: Theme.displayFont
                            font.pixelSize: Theme.fontMd
                            font.weight: Font.DemiBold
                            color: Theme.ink
                        }
                        Item { Layout.fillWidth: true }
                        Label {
                            text: app.pdf.pageCount
                            font.pixelSize: Theme.fontXs
                            color: Theme.stoneDark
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
                            height: 140
                            radius: Theme.radiusSm
                            color: app.pdf.currentPage === index ? Theme.claySoft : Theme.surface
                            border.width: app.pdf.currentPage === index ? 2 : 1
                            border.color: app.pdf.currentPage === index ? Theme.clay : Theme.rule

                            PdfPageImage {
                                anchors.top: parent.top
                                anchors.topMargin: 7
                                anchors.horizontalCenter: parent.horizontalCenter
                                document: pdfDoc
                                currentFrame: index
                                asynchronous: true
                                fillMode: Image.PreserveAspectFit
                                width: 88
                                height: 104
                                sourceSize.width: 176
                                sourceSize.height: 208
                            }

                            Label {
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 5
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: String(index + 1)
                                font.pixelSize: Theme.fontXs
                                font.weight: app.pdf.currentPage === index ? Font.DemiBold : Font.Normal
                                color: app.pdf.currentPage === index ? Theme.clay : Theme.stoneDark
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
                            glyph: "页面与文件"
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
                    anchors.margins: Theme.spaceLg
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
                    glyph: "页面与文件"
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
                color: Theme.paper

                Rectangle {
                    anchors.left: parent.left
                    width: 1
                    height: parent.height
                    color: Theme.rule
                }

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 0

                    TabBar {
                        Layout.fillWidth: true
                        background: Rectangle { color: Theme.paper }

                        TabButton {
                            id: searchTab
                            text: "搜索"
                            font.pixelSize: Theme.fontMd
                            onClicked: root.sideTab = "search"
                            background: Rectangle {
                                color: "transparent"
                                Rectangle {
                                    visible: searchTab.checked
                                    anchors.bottom: parent.bottom
                                    width: parent.width
                                    height: 2
                                    color: Theme.clay
                                }
                            }
                            contentItem: Label {
                                text: searchTab.text
                                font.pixelSize: Theme.fontMd
                                font.weight: searchTab.checked ? Font.DemiBold : Font.Normal
                                color: searchTab.checked ? Theme.clay : Theme.stoneDark
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                        TabButton {
                            id: bookmarksTab
                            text: "书签"
                            font.pixelSize: Theme.fontMd
                            onClicked: root.sideTab = "bookmarks"
                            background: Rectangle {
                                color: "transparent"
                                Rectangle {
                                    visible: bookmarksTab.checked
                                    anchors.bottom: parent.bottom
                                    width: parent.width
                                    height: 2
                                    color: Theme.clay
                                }
                            }
                            contentItem: Label {
                                text: bookmarksTab.text
                                font.pixelSize: Theme.fontMd
                                font.weight: bookmarksTab.checked ? Font.DemiBold : Font.Normal
                                color: bookmarksTab.checked ? Theme.clay : Theme.stoneDark
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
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
                                        color: Theme.stoneDark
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
                                    spacing: 0
                                    model: pdfView.searchModel
                                    delegate: Rectangle {
                                        width: ListView.view.width
                                        height: 56
                                        color: resultMouse.containsMouse ? Theme.surfaceHover : "transparent"
                                        Rectangle {
                                            anchors.bottom: parent.bottom
                                            width: parent.width
                                            height: 1
                                            color: Theme.rule
                                        }
                                        ColumnLayout {
                                            anchors.fill: parent
                                            anchors.leftMargin: Theme.spaceSm
                                            anchors.rightMargin: Theme.spaceSm
                                            spacing: 2
                                            Label {
                                                text: "第 " + (model.page + 1) + " 页"
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.DemiBold
                                                color: Theme.clay
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: (model.contextBefore || "") + "「" + searchField.text + "」" + (model.contextAfter || "")
                                                font.pixelSize: Theme.fontXs
                                                color: Theme.inkSecondary
                                                elide: Text.ElideRight
                                                maximumLineCount: 1
                                            }
                                        }
                                        MouseArea {
                                            id: resultMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                pdfView.searchModel.currentResult = index
                                                pdfView.goToPage(model.page)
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
                                spacing: 0
                                model: bookmarkModel
                                delegate: Rectangle {
                                    width: ListView.view.width
                                    height: 38
                                    color: markMouse.containsMouse ? Theme.surfaceHover : "transparent"
                                    Rectangle {
                                        anchors.bottom: parent.bottom
                                        width: parent.width
                                        height: 1
                                        color: Theme.rule
                                    }
                                    Label {
                                        anchors.fill: parent
                                        leftPadding: (model.level || 0) * 12 + Theme.spaceSm
                                        rightPadding: Theme.spaceSm
                                        text: model.title
                                        font.pixelSize: Theme.fontMd
                                        color: Theme.ink
                                        elide: Text.ElideRight
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                    MouseArea {
                                        id: markMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: pdfView.goToPage(model.page)
                                    }
                                }
                            }
                            EmptyState {
                                anchors.centerIn: parent
                                visible: bookmarkModel.count === 0
                                glyph: "文本与转换"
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
