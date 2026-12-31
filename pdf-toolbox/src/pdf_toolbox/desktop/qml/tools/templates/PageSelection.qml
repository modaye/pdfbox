import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs 6.12
import QtQuick.Pdf
import Toolbox.UI 1.0
import "../../components"

Rectangle {
    id: root
    color: "transparent"

    property var selectedPages: []
    property string previewSource: ""
    property int lastAnchorPage: -1

    readonly property bool isInsertTool: app.form.toolId === "pdf.insert"
    readonly property bool isReorderTool: app.form.toolId === "pdf.reorder"
    readonly property bool preselectAllOnLoad: root.emptyMeansAll || root.isReorderTool
    readonly property bool emptyMeansAll: app.form.toolId === "pdf.rotate"
                                          || root.isInsertTool
                                          || app.form.toolId === "pdf.filter_pages"
                                          || app.form.toolId === "pdf.crop"
                                          || app.form.toolId === "pdf.resize"
                                          || app.form.toolId === "pdf.nup"
    readonly property string selectionHint: {
        switch (app.form.toolId) {
        case "pdf.rotate": return "默认选中全部页面；取消页面前请确认最终旋转范围。"
        case "pdf.reorder": return "按点击顺序编排页面；取消后重新点击，可把页面追加到新位置。"
        case "pdf.crop": return "默认裁剪全部页面；选择页面可限定裁剪范围。"
        case "pdf.resize": return "默认调整全部页面；选择页面可限定尺寸调整范围。"
        case "pdf.nup": return "默认拼版全部页面；选择页面可限定参与拼版的范围。"
        case "pdf.split": return "选择要拆分的页面范围，所选范围会分别输出。"
        case "pdf.extract": return "选择需要提取到新 PDF 的页面。"
        case "pdf.delete_pages": return "选择要从输出文档中移除的页面。"
        case "pdf.duplicate_pages": return "选择需要复制并追加到文档的页面。"
        case "pdf.insert": return "默认选中插入来源的全部页面；取消页面前请确认最终导入范围。"
        case "pdf.filter_pages": return "默认检查全部页面；选择页面可限定关键词筛选的范围。"
        default: return "点击页面卡片多选，按住 Shift 可连续选择一段页面。"
        }
    }

    function syncPreviewSource() {
        var path = isInsertTool
                   ? app.form.fieldValue("insert_from.path")
                   : app.form.fieldValue("source.path")
        var next = path ? app.localFileUrl(path) : ""
        if (next !== previewSource) {
            previewSource = next
            selectedPages = []
            lastAnchorPage = -1
            publishSelection()
        }
    }

    function togglePage(pageNumber, shiftHeld) {
        if (shiftHeld && lastAnchorPage > 0 && !root.isReorderTool) {
            var lo = Math.min(lastAnchorPage, pageNumber)
            var hi = Math.max(lastAnchorPage, pageNumber)
            var merged = root.selectedPages.slice(0)
            for (var p = lo; p <= hi; p++) {
                if (merged.indexOf(p) < 0) merged.push(p)
            }
            merged.sort(function(a, b) { return a - b })
            selectedPages = merged
            publishSelection()
            return
        }
        var next = []
        var found = false
        for (var i = 0; i < selectedPages.length; i++) {
            if (selectedPages[i] === pageNumber) found = true
            else next.push(selectedPages[i])
        }
        if (!found) next.push(pageNumber)
        else if (next.length === 0 && root.emptyMeansAll) next = selectedPages.slice(0)
        if (!root.isReorderTool) next.sort(function(a, b) { return a - b })
        selectedPages = next
        lastAnchorPage = pageNumber
        publishSelection()
    }

    function rangeText() {
        if (root.isReorderTool) return selectedPages.join(",")
        if (selectedPages.length === 0) return ""
        var parts = []
        var start = selectedPages[0]
        var end = start
        for (var i = 1; i < selectedPages.length; i++) {
            var value = selectedPages[i]
            if (value === end + 1) end = value
            else {
                parts.push(start === end ? String(start) : start + "-" + end)
                start = value
                end = value
            }
        }
        parts.push(start === end ? String(start) : start + "-" + end)
        return parts.join(",")
    }

    function publishSelection() {
        app.form.setField(root.isReorderTool ? "order" : "ranges", rangeText())
    }

    function selectAll() {
        var next = []
        for (var i = 1; i <= pageDoc.pageCount; i++) next.push(i)
        selectedPages = next
        lastAnchorPage = -1
        publishSelection()
    }

    function isOriginalOrder() {
        if (selectedPages.length !== pageDoc.pageCount) return false
        for (var i = 0; i < selectedPages.length; i++) {
            if (selectedPages[i] !== i + 1) return false
        }
        return true
    }

    function chooseSource(fieldPath, url) {
        var path = app.urlToLocal(url)
        if (!path) return
        app.form.setField(fieldPath, path)
        if (fieldPath === "source.path") app.openPdf(path)
        syncPreviewSource()
    }

    property string pendingSourceField: "source.path"

    FileDialog {
        id: sourceDialog
        title: "选择源 PDF"
        fileMode: FileDialog.OpenFile
        nameFilters: ["PDF 文件 (*.pdf)"]
        onAccepted: root.chooseSource(root.pendingSourceField, selectedFile)
    }

    PdfDocument {
        id: pageDoc
        source: root.previewSource
        onStatusChanged: {
            if (status === PdfDocument.Ready && root.preselectAllOnLoad && root.selectedPages.length === 0) {
                root.selectAll()
            } else if (status !== PdfDocument.Ready) {
                root.selectedPages = []
                root.publishSelection()
            }
        }
    }

    Connections {
        target: app.form
        function onParamsChanged() { root.syncPreviewSource() }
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
                    text: "选择页面"
                    font.family: Theme.displayFont
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    color: Theme.ink
                }
                Label {
                    Layout.fillWidth: true
                    text: pageDoc.status === PdfDocument.Ready
                          ? root.selectionHint
                          : (root.isInsertTool ? "先选择目标 PDF 和插入来源 PDF。" : "选择源 PDF 后，可直接点击页面进行多选")
                    font.family: Theme.bodyFont
                    font.pixelSize: 12
                    color: Theme.stoneDark
                    elide: Text.ElideRight
                }
            }

            AppButton {
                variant: "quiet"
                text: "全选"
                enabled: pageDoc.status === PdfDocument.Ready && pageDoc.pageCount > 0
                onClicked: root.selectAll()
            }
            AppButton {
                variant: "quiet"
                text: root.isReorderTool ? "还原原序" : (root.emptyMeansAll ? "重置全部" : "清空")
                enabled: root.isReorderTool
                         ? !root.isOriginalOrder()
                         : (root.selectedPages.length > 0
                            && (!root.emptyMeansAll || root.selectedPages.length !== pageDoc.pageCount))
                onClicked: {
                    if (root.emptyMeansAll || root.isReorderTool) root.selectAll()
                    else {
                        root.selectedPages = []
                        root.publishSelection()
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceSm

            AppButton {
                variant: "secondary"
                text: root.isInsertTool
                      ? (app.form.fieldValue("source.path") ? "更换目标 PDF" : "选择目标 PDF")
                      : (app.form.fieldValue("source.path") ? "更换 PDF" : "选择 PDF")
                onClicked: {
                    root.pendingSourceField = "source.path"
                    sourceDialog.open()
                }
            }
            AppButton {
                visible: root.isInsertTool
                variant: "primary"
                text: app.form.fieldValue("insert_from.path") ? "更换插入来源" : "选择插入来源"
                onClicked: {
                    root.pendingSourceField = "insert_from.path"
                    sourceDialog.open()
                }
            }
            Item { Layout.fillWidth: true }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(360, Math.max(240, root.height * 0.44))
            color: Theme.canvas
            border.width: 1
            border.color: Theme.rule
            clip: true

            GridView {
                id: pageGrid
                anchors.fill: parent
                anchors.margins: Theme.spaceMd
                clip: true
                cellWidth: 112
                cellHeight: 146
                model: pageDoc.status === PdfDocument.Ready ? pageDoc.pageCount : 0
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                delegate: Item {
                    width: pageGrid.cellWidth
                    height: pageGrid.cellHeight

                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 5
                        radius: Theme.radiusSm
                        color: root.selectedPages.indexOf(index + 1) >= 0 ? Theme.claySoft : Theme.surface
                        border.width: root.selectedPages.indexOf(index + 1) >= 0 ? 2 : 1
                        border.color: root.selectedPages.indexOf(index + 1) >= 0 ? Theme.clay : Theme.rule

                        PdfPageImage {
                            anchors.top: parent.top
                            anchors.topMargin: 8
                            anchors.horizontalCenter: parent.horizontalCenter
                            document: pageDoc
                            currentFrame: index
                            asynchronous: true
                            fillMode: Image.PreserveAspectFit
                            width: 76
                            height: 100
                            sourceSize.width: 152
                            sourceSize.height: 200
                        }

                        Label {
                            anchors.left: parent.left
                            anchors.bottom: parent.bottom
                            anchors.leftMargin: 9
                            anchors.bottomMargin: 6
                            text: "第 " + (index + 1) + " 页"
                            font.pixelSize: Theme.fontXs
                            color: root.selectedPages.indexOf(index + 1) >= 0 ? Theme.clay : Theme.stoneDark
                        }

                        Rectangle {
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 7
                            width: 16
                            height: 16
                            radius: 8
                            color: root.selectedPages.indexOf(index + 1) >= 0 ? Theme.clay : Theme.surface
                            border.width: 1
                            border.color: root.selectedPages.indexOf(index + 1) >= 0 ? Theme.clay : Theme.ruleStrong
                            Label {
                                anchors.centerIn: parent
                                text: {
                                    var selectedIndex = root.selectedPages.indexOf(index + 1)
                                    if (selectedIndex < 0) return ""
                                    return root.isReorderTool ? String(selectedIndex + 1) : "✓"
                                }
                                color: Theme.surface
                                font.pixelSize: 10
                                font.weight: Font.Bold
                            }
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.togglePage(index + 1, mouse.modifiers & Qt.ShiftModifier)
                        }
                    }
                }
            }

            EmptyState {
                anchors.centerIn: parent
                visible: pageDoc.status !== PdfDocument.Ready
                glyph: "页面与文件"
                title: "等待源文档"
                hint: "点击上方「选择 PDF」载入要处理的文档"
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Label {
                Layout.fillWidth: true
                text: root.selectedPages.length > 0
                      ? "已选择 " + root.selectedPages.length + " 页 · " + root.rangeText()
                      : (app.form.toolId === "pdf.rotate" ? "未选择页面时，将按全部页面执行" : "尚未选择页面")
                font.pixelSize: Theme.fontSm
                font.weight: root.selectedPages.length > 0 ? Font.DemiBold : Font.Normal
                color: root.selectedPages.length > 0 ? Theme.clay : Theme.stoneDark
                elide: Text.ElideRight
            }
            Label {
                visible: app.pdf.documentPath.length > 0
                text: app.pdf.title || app.pdf.documentPath
                font.pixelSize: Theme.fontXs
                color: Theme.stone
                elide: Text.ElideMiddle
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
            excludedPaths: root.isReorderTool
                           ? ["order", "source.path"]
                           : (root.isInsertTool
                              ? ["ranges", "source.path", "insert_from.path"]
                              : ["ranges", "source.path"])
        }
    }

    Component.onCompleted: syncPreviewSource()
}
