import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"
import "templates"

Rectangle {
    id: root
    color: Theme.surface
    radius: Theme.radiusLg
    border.width: 1
    border.color: Theme.border
    clip: true

    property string toolTitle: ""
    property string toolDescription: ""
    property string toolRisk: "low"
    property string toolTemplate: "simple_form"

    function syncToolInfo() {
        var id = app.form.toolId
        for (var i = 0; i < app.catalog.rowCount(); i++) {
            var idx = app.catalog.index(i, 0)
            if (app.catalog.data(idx, Qt.UserRole + 1) === id) {
                root.toolTitle = app.catalog.data(idx, Qt.UserRole + 2) || ""
                root.toolDescription = app.catalog.data(idx, Qt.UserRole + 3) || ""
                root.toolRisk = app.catalog.data(idx, Qt.UserRole + 5) || "low"
                root.toolTemplate = app.catalog.data(idx, Qt.UserRole + 9) || "simple_form"
                return
            }
        }
        root.toolTitle = id || "选择一个工具"
        root.toolDescription = ""
        root.toolRisk = "low"
        root.toolTemplate = "simple_form"
    }

    Connections {
        target: app.form
        function onFieldsChanged() { root.syncToolInfo() }
    }
    Component.onCompleted: syncToolInfo()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.spaceLg
        spacing: Theme.spaceMd

        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spaceMd

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3

                Label {
                    text: root.toolTitle || "选择一个工具"
                    font.pixelSize: Theme.fontXl
                    font.weight: Font.DemiBold
                    color: Theme.text
                    elide: Text.ElideRight
                }
                Label {
                    Layout.fillWidth: true
                    text: root.toolDescription || "从左侧选择操作，配置参数后即可执行。"
                    font.pixelSize: Theme.fontSm
                    color: Theme.textSecondary
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
            }

            RiskChip {
                visible: root.toolRisk === "high" || root.toolRisk === "critical" || root.toolRisk === "medium"
                level: root.toolRisk
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.border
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

    Component {
        id: simpleTemplate
        SimpleForm { }
    }
    Component {
        id: pageSelectionTemplate
        PageSelection { }
    }
    Component {
        id: multiFileTemplate
        MultiFileQueue { }
    }
    Component {
        id: imageQueueTemplate
        ImageFileQueue { }
    }
}
