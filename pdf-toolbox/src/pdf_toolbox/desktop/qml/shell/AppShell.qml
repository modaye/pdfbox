import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../views"
import "../tools"
import "../workbench"
import "../batch"
import "../tasks"
import "../components"

Rectangle {
    id: root
    objectName: "appShell"
    color: Theme.paper

    readonly property string currentView: app.view
    property string statusText: "就绪 · 本地离线模式"
    readonly property var viewOrder: ["workbench", "document", "tools", "batch", "tasks"]

    signal pickFileRequested()

    function navigate(view) {
        app.setView(view)
    }

    function openDocument(path) {
        if (!path) return
        if (app.openPdf(path)) {
            app.setView("document")
            root.statusText = "已打开文档"
        } else {
            root.statusText = app.pdf.errorString.length > 0 ? app.pdf.errorString : "无法打开文件"
        }
    }

    function openTool(toolId) {
        app.selectTool(toolId)
        app.setView("tools")
        root.statusText = "已选择操作"
    }

    function appendMergeFiles(urls) {
        var items = []
        try {
            var raw = app.form.fieldValue("inputs")
            items = raw ? JSON.parse(raw) : []
            if (!Array.isArray(items)) items = []
        } catch (e) {
            items = []
        }

        for (var i = 0; i < urls.length; i++) {
            var path = app.urlToLocal(urls[i])
            if (!path || !/\.pdf$/i.test(path)) continue
            var exists = false
            for (var j = 0; j < items.length; j++) {
                if (items[j].source && items[j].source.path === path) exists = true
            }
            if (!exists) items.push({"source": {"path": path}})
        }
        app.form.setField("inputs", JSON.stringify(items))
    }

    function appendImageFiles(urls) {
        var items = []
        try {
            var raw = app.form.fieldValue("images")
            items = raw ? JSON.parse(raw) : []
            if (!Array.isArray(items)) items = []
        } catch (e) {
            items = []
        }

        for (var i = 0; i < urls.length; i++) {
            var path = app.urlToLocal(urls[i])
            if (!path || !/\\.(png|jpe?g|webp|bmp)$/i.test(path)) continue
            if (items.indexOf(path) < 0) items.push(path)
        }
        app.form.setField("images", JSON.stringify(items))
    }

    Shortcut {
        sequences: ["Ctrl+K"]
        context: Qt.ApplicationShortcut
        onActivated: {
            app.setView("tools")
            toolLibrary.focusSearch()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        AppTopBar {
            Layout.fillWidth: true
            docTitle: app.pdf.documentPath.length > 0
                      ? (app.pdf.title || app.pdf.documentPath)
                      : ""
            hasDocument: app.pdf.documentPath.length > 0
            runningCount: app.tasks.runningCount
            onPickFileRequested: root.pickFileRequested()
            onOpenTasksRequested: taskDrawer.open()
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            NavigationRail {
                Layout.fillHeight: true
                runningCount: app.tasks.runningCount
                currentView: root.currentView
                onNavigate: function(view) { root.navigate(view) }
            }

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: root.viewOrder.indexOf(root.currentView)

                WorkbenchView {
                    onPickFileRequested: root.pickFileRequested()
                    onOpenToolRequested: function(toolId) { root.openTool(toolId) }
                    onOpenDocumentRequested: function(path) { root.openDocument(path) }
                    onOpenAllTasksRequested: root.navigate("tasks")
                }

                ReaderView { }

                Rectangle {
                    color: Theme.paper
                    RowLayout {
                        anchors.fill: parent
                        spacing: 0

                        ToolLibrary {
                            id: toolLibrary
                            Layout.fillHeight: true
                            Layout.preferredWidth: 300
                            Layout.minimumWidth: 260
                            Layout.maximumWidth: 340
                        }

                        Rectangle {
                            Layout.preferredWidth: 1
                            Layout.fillHeight: true
                            color: Theme.rule
                        }

                        OperationWorkspace {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.minimumWidth: 360
                        }
                    }
                }

                BatchPlaceholder {
                    onGoToolsRequested: root.navigate("tools")
                }

                TaskCenterView { }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Theme.footerHeight
            color: Theme.paper

            Rectangle {
                anchors.top: parent.top
                width: parent.width
                height: 1
                color: Theme.rule
            }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Theme.spaceXl
                anchors.rightMargin: Theme.spaceXl
                spacing: Theme.spaceSm

                Rectangle {
                    width: 5
                    height: 5
                    radius: 2.5
                    color: app.pdf.errorString.length > 0 ? Theme.rust : Theme.moss
                }
                Label {
                    Layout.fillWidth: true
                    text: app.pdf.errorString.length > 0 ? app.pdf.errorString : root.statusText
                    font.pixelSize: 10
                    color: app.pdf.errorString.length > 0 ? Theme.rust : Theme.stoneDark
                    elide: Text.ElideRight
                }
                Label {
                    text: app.pdf.pageCount > 0
                          ? app.pdf.currentPage + 1 + " / " + app.pdf.pageCount + " 页"
                          : "未打开文档"
                    font.pixelSize: 10
                    color: Theme.stoneDark
                }
                Label {
                    text: "本地离线"
                    font.pixelSize: 10
                    color: Theme.stone
                }
            }
        }
    }

    TaskDrawer {
        id: taskDrawer
        y: 0
        height: root.height
        onOpenAllTasksRequested: root.navigate("tasks")
    }

    DropArea {
        anchors.fill: parent
        onDropped: {
            if (!drop.hasUrls || drop.urls.length === 0) return
            if (root.currentView === "tools" && app.form.toolId === "pdf.merge") {
                root.appendMergeFiles(drop.urls)
            } else if (root.currentView === "tools" && app.form.toolId === "pdf.from_images") {
                root.appendImageFiles(drop.urls)
            } else {
                var local = app.urlToLocal(drop.urls[0])
                if (local) root.openDocument(local)
            }
        }
    }
}
