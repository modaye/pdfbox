import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs 6.12
import Toolbox.UI 1.0
import "shell"

ApplicationWindow {
    id: win
    visible: true
    width: 1440
    height: 900
    minimumWidth: 1024
    minimumHeight: 640
    title: "PDF Toolbox · 本地离线工具箱"
    color: Theme.bg

    Material.theme: Material.Light
    Material.accent: Theme.accent
    Material.primary: Theme.accent

    AppShell {
        id: shell
        anchors.fill: parent
        onPickFileRequested: openPdfDialog.open()
    }

    FileDialog {
        id: openPdfDialog
        title: "选择 PDF 文件"
        nameFilters: ["PDF 文件 (*.pdf)", "所有文件 (*)"]
        fileMode: FileDialog.OpenFile
        onAccepted: {
            var path = app.urlToLocal(selectedFile)
            if (path) {
                shell.openDocument(path)
            }
        }
    }

    Connections {
        target: app
        function onOpenFileRequested(path) {
            shell.openDocument(path)
        }
    }
}
