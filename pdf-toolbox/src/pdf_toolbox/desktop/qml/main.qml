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
    color: Theme.paper
    font.family: Theme.uiFont
    font.pixelSize: Theme.fontMd

    Material.theme: Material.Light
    Material.primary: Theme.ink
    Material.accent: Theme.clay
    Material.background: Theme.paper
    Material.elevation: 0

    palette.text: Theme.ink
    palette.windowText: Theme.ink
    palette.buttonText: Theme.ink
    palette.base: Theme.surface
    palette.window: Theme.paper
    palette.button: Theme.surface
    palette.highlight: Theme.clay
    palette.highlightedText: Theme.surface
    palette.mid: Theme.rule
    palette.dark: Theme.inkSecondary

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
