import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"
import "templates"

Rectangle {
    id: root
    color: Theme.paper
    clip: true

    property string toolTitle: ""
    property string toolDescription: ""
    property string toolRisk: "low"
    property string toolTemplate: "simple_form"
    property string toolId: ""

    function syncToolInfo() {
        var id = app.form.toolId
        for (var i = 0; i < app.catalog.rowCount(); i++) {
            var idx = app.catalog.index(i, 0)
            if (app.catalog.data(idx, Qt.UserRole + 1) === id) {
                root.toolTitle = app.catalog.data(idx, Qt.UserRole + 2) || ""
                root.toolDescription = app.catalog.data(idx, Qt.UserRole + 3) || ""
                root.toolRisk = app.catalog.data(idx, Qt.UserRole + 5) || "low"
                root.toolTemplate = app.catalog.data(idx, Qt.UserRole + 9) || "simple_form"
                root.toolId = id
                return
            }
        }
        root.toolTitle = id || "选择一个工具"
        root.toolDescription = ""
        root.toolRisk = "low"
        root.toolTemplate = "simple_form"
        root.toolId = id || ""
    }

    Connections {
        target: app.form
        function onFieldsChanged() { root.syncToolInfo() }
    }
    Component.onCompleted: syncToolInfo()

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: Theme.spaceXxl
        anchors.rightMargin: Theme.spaceXxl
        anchors.topMargin: Theme.spaceXl
        spacing: Theme.spaceMd

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceLg

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 5

                Label {
                    text: root.toolTitle || "选择一个工具"
                    font.family: Theme.displayFont
                    font.pixelSize: 26
                    font.weight: Font.Bold
                    color: Theme.ink
                    elide: Text.ElideRight
                }
                Label {
                    Layout.fillWidth: true
                    text: root.toolDescription || "从左侧选择操作，配置参数后即可执行。"
                    font.family: Theme.bodyFont
                    font.pixelSize: Theme.fontMd
                    color: Theme.stoneDark
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
            }

            ColumnLayout {
                spacing: 4
                RiskChip { level: root.toolRisk }
                Label {
                    visible: root.toolId.length > 0
                    text: root.toolId
                    font.pixelSize: 10
                    color: Theme.stone
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.ruleStrong
        }

        Loader {
            id: templateLoader
            Layout.fillWidth: true
            Layout.fillHeight: true
            sourceComponent: {
                switch (root.toolTemplate) {
                case "page_selection": return pageSelectionTemplate
                case "multi_file_queue": return multiFileTemplate
                case "image_queue": return imageQueueTemplate
                default: return simpleTemplate
                }
            }
        }
    }

    Component { id: simpleTemplate; SimpleForm { } }
    Component { id: pageSelectionTemplate; PageSelection { } }
    Component { id: multiFileTemplate; MultiFileQueue { } }
    Component { id: imageQueueTemplate; ImageFileQueue { } }
}
