import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs 6.12
import Toolbox.UI 1.0
import "../../components"

Rectangle {
    id: root
    color: "transparent"
    signal runRequested(string toolId)

    property string pendingPath: ""
    property bool pendingDirectory: false
    property var excludedPaths: []

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        ListView {
            id: fieldsView
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            topMargin: Theme.spaceLg
            bottomMargin: Theme.spaceSm
            spacing: Theme.spaceMd
            model: app.form.fields
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: ColumnLayout {
                id: fieldRow
                x: 0
                width: ListView.view.width - Theme.spaceSm
                spacing: 5
                property string fieldPath: model.path
                property string fieldLabel: model.label
                property string fieldWidget: model.widget
                property string fieldType: model.fieldType
                property var fieldChoices: model.choices ? String(model.choices).split("|") : []
                property var fieldValue: model.value
                property bool fieldRequired: model.required
                property bool fieldVisible: root.excludedPaths.indexOf(fieldPath) < 0

                visible: fieldVisible
                height: fieldVisible ? implicitHeight : 0

                Label {
                    Layout.fillWidth: true
                    text: fieldLabel + (fieldRequired ? " *" : "")
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    color: Theme.textSecondary
                    elide: Text.ElideRight
                }

                Loader {
                    Layout.fillWidth: true
                    sourceComponent: {
                        switch (fieldWidget) {
                        case "checkbox": return checkboxComp
                        case "combo": return comboComp
                        case "multichoice": return multichoiceComp
                        case "list": return listComp
                        case "json": return jsonComp
                        case "password": return passwordComp
                        case "file":
                        case "directory": return pickerComp
                        case "text":
                        case "number": return textComp
                        default: return unsupportedComp
                        }
                    }
                }

                Label {
                    Layout.fillWidth: true
                    visible: model.description && model.description.length > 0
                    text: model.description
                    font.pixelSize: Theme.fontXs
                    color: Theme.textMuted
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }

                Component {
                    id: textComp
                    TextField {
                        width: parent.width
                        implicitHeight: 38
                        topPadding: 6
                        bottomPadding: 6
                        leftPadding: 12
                        rightPadding: 12
                        font.pixelSize: Theme.fontSm
                        text: fieldValue === null || fieldValue === undefined ? "" : String(fieldValue)
                        validator: fieldType === "integer" ? intVal : (fieldType === "number" ? doubleVal : null)
                        onTextEdited: app.form.setField(fieldPath, text)
                    }
                }
                IntValidator { id: intVal }
                DoubleValidator { id: doubleVal }

                Component {
                    id: unsupportedComp
                    Label {
                        width: parent.width
                        text: "此参数控件暂不支持，请联系开发者完善交互定义。"
                        color: Theme.danger
                        font.pixelSize: Theme.fontXs
                        wrapMode: Text.WordWrap
                    }
                }

                Component {
                    id: passwordComp
                    TextField {
                        width: parent.width
                        implicitHeight: 38
                        topPadding: 6
                        bottomPadding: 6
                        leftPadding: 12
                        rightPadding: 12
                        font.pixelSize: Theme.fontSm
                        echoMode: TextInput.Password
                        text: fieldValue ? String(fieldValue) : ""
                        onTextEdited: app.form.setField(fieldPath, text)
                    }
                }

                Component {
                    id: pickerComp
                    RowLayout {
                        spacing: Theme.spaceXs
                        TextField {
                            Layout.fillWidth: true
                            implicitHeight: 38
                            topPadding: 6
                            bottomPadding: 6
                            leftPadding: 12
                            rightPadding: 12
                            font.pixelSize: Theme.fontSm
                            readOnly: true
                            text: fieldValue ? String(fieldValue) : ""
                        }
                        Button {
                            text: "浏览"
                            flat: true
                            implicitHeight: 38
                            onClicked: {
                                root.pendingPath = fieldPath
                                root.pendingDirectory = fieldWidget === "directory"
                                if (root.pendingDirectory) folderPickerDialog.open()
                                else filePickerDialog.open()
                            }
                        }
                    }
                }

                Component {
                    id: listComp
                    TextField {
                        width: parent.width
                        implicitHeight: 38
                        topPadding: 6
                        bottomPadding: 6
                        leftPadding: 12
                        rightPadding: 12
                        font.pixelSize: Theme.fontSm
                        placeholderText: "多个值请用英文逗号分隔"
                        text: fieldValue ? String(fieldValue) : ""
                        onTextEdited: app.form.setField(fieldPath, text)
                    }
                }

                Component {
                    id: jsonComp
                    TextArea {
                        width: parent.width
                        implicitHeight: 96
                        topPadding: 8
                        bottomPadding: 8
                        leftPadding: 12
                        rightPadding: 12
                        font.pixelSize: Theme.fontSm
                        text: fieldValue ? String(fieldValue) : (fieldType === "array" ? "[]" : "{}")
                        selectByMouse: true
                        onTextEdited: app.form.setField(fieldPath, text)
                    }
                }

                Component {
                    id: comboComp
                    ComboBox {
                        width: parent.width
                        implicitHeight: 38
                        topPadding: 4
                        bottomPadding: 4
                        leftPadding: 12
                        font.pixelSize: Theme.fontSm
                        model: {
                            var labels = []
                            for (var i = 0; i < fieldChoices.length; i++)
                                labels.push(root.choiceLabel(String(fieldChoices[i])))
                            return labels
                        }
                        Component.onCompleted: {
                            for (var i = 0; i < fieldChoices.length; i++) {
                                if (String(fieldChoices[i]) === String(fieldValue)) {
                                    currentIndex = i
                                    break
                                }
                            }
                        }
                        onActivated: app.form.setField(fieldPath, fieldChoices[index])
                    }
                }

                Component {
                    id: checkboxComp
                    CheckBox {
                        text: fieldValue ? "启用" : "未启用"
                        font.pixelSize: Theme.fontSm
                        checked: !!fieldValue
                        onToggled: app.form.setField(fieldPath, checked)
                    }
                }

                Component {
                    id: multichoiceComp
                    Flow {
                        width: parent.width
                        spacing: Theme.spaceXs
                        Repeater {
                            model: fieldChoices
                            delegate: CheckBox {
                                text: String(modelData)
                                font.pixelSize: Theme.fontSm
                                checked: String(fieldValue).split(",").indexOf(String(modelData)) >= 0
                                onToggled: app.form.setChoice(fieldPath, String(modelData))
                            }
                        }
                    }
                }
            }
        }

        Label {
            Layout.fillWidth: true
            visible: app.form.validationError.length > 0
            text: app.form.validationError
            font.pixelSize: Theme.fontXs
            color: Theme.danger
            wrapMode: Text.WordWrap
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: Theme.spaceSm
            height: 1
            color: Theme.border
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Theme.spaceMd
            spacing: Theme.spaceSm

            Label {
                Layout.fillWidth: true
                text: "将生成新文件，源 PDF 保持不变"
                font.pixelSize: Theme.fontXs
                color: Theme.textMuted
                elide: Text.ElideRight
            }
            Button {
                text: "重置"
                flat: true
                implicitHeight: 38
                enabled: app.form.toolId.length > 0
                onClicked: app.resetForm()
            }
            Button {
                id: runButton
                text: "运行工具"
                highlighted: true
                implicitHeight: 38
                enabled: app.form.toolId.length > 0 && app.form.validationError.length === 0
                onClicked: {
                    var params = app.form.paramsJson()
                    var id = app.runTool(app.form.toolId, params)
                    if (id) root.runRequested(app.form.toolId)
                }
            }
        }
    }

    FileDialog {
        id: filePickerDialog
        title: "选择 PDF 文件"
        fileMode: FileDialog.OpenFile
        nameFilters: ["PDF 文件 (*.pdf)", "所有文件 (*)"]
        onAccepted: {
            var local = app.urlToLocal(selectedFile)
            if (root.pendingPath && local) {
                app.form.setField(root.pendingPath, local)
                if (root.pendingPath === "source.path"
                    || root.pendingPath === "first.path"
                    || root.pendingPath === "second.path") app.openPdf(local)
            }
        }
    }

    FolderDialog {
        id: folderPickerDialog
        title: "选择输出目录"
        onAccepted: {
            var local = app.urlToLocal(selectedFolder)
            if (root.pendingPath && local) app.form.setField(root.pendingPath, local)
        }
    }

    function choiceLabel(value) {
        switch (value) {
        case "fail": return "失败（不覆盖）"
        case "auto_rename": return "自动重命名"
        case "replace_with_backup": return "替换并备份"
        default: return value
        }
    }
}
