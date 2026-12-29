import QtQuick
import QtQuick.Controls.Material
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

    function templateLabel(t) {
        switch (t) {
        case "page_selection": return "页面选择模板 · P3 完整实现"
        case "multi_file_queue": return "多文件队列模板 · P3 完整实现"
        case "security_workflow": return "安全操作模板 · P3 完整实现"
        case "inspection": return "检查分析模板 · P3 完整实现"
        case "conversion": return "文档转换模板 · P3 完整实现"
        default: return "通用表单模板"
        }
    }

    Connections {
        target: app.form
        function onFieldsChanged() { root.syncToolInfo() }
    }
    Component.onCompleted: syncToolInfo()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.spaceXl
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.bottomMargin: Theme.spaceLg
            spacing: Theme.spaceMd

            Rectangle {
                Layout.preferredWidth: 44
                Layout.preferredHeight: 44
                Layout.alignment: Qt.AlignTop
                radius: 12
                color: Theme.accentSoft
                Icon {
                    anchors.centerIn: parent
                    source: Qt.resolvedUrl("../icons/tools.svg")
                    size: 20
                    color: Theme.accent
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spaceSm
                    Label {
                        Layout.fillWidth: true
                        text: root.toolTitle
                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                        color: Theme.text
                        elide: Text.ElideRight
                    }
                    RiskChip {
                        visible: root.toolRisk !== "low"
                        level: root.toolRisk
                    }
                }
                Label {
                    Layout.fillWidth: true
                    text: root.toolDescription
                    font.pixelSize: Theme.fontSm
                    color: Theme.textSecondary
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
                Rectangle {
                    implicitWidth: tplLabel.implicitWidth + 16
                    implicitHeight: 22
                    radius: Theme.radiusPill
                    color: Theme.surfaceAlt
                    border.width: 1
                    border.color: Theme.border
                    Label {
                        id: tplLabel
                        anchors.centerIn: parent
                        text: root.templateLabel(root.toolTemplate)
                        font.pixelSize: 10
                        color: Theme.textMuted
                    }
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
        }
    }
}
