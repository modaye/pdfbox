import QtQuick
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
            topMargin: Theme.spaceXs
            bottomMargin: Theme.spaceLg
            spacing: Theme.spaceMd
            model: app.form.fields
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: ColumnLayout {
                id: fieldRow
                x: 0
                width: ListView.view.width - Theme.spaceSm
                spacing: 6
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
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    color: Theme.inkSecondary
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
                    color: Theme.stoneDark
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }

                Component {
                    id: textComp
                    TextField {
                        width: parent.width
                        implicitHeight: 40
                        leftPadding: 12
                        rightPadding: 12
                        topPadding: 8
                        bottomPadding: 8
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontMd
                        color: Theme.ink
                        placeholderTextColor: Theme.stone
                        selectByMouse: true
                        text: fieldValue === null || fieldValue === undefined ? "" : String(fieldValue)
                        validator: fieldType === "integer" ? intVal : (fieldType === "number" ? doubleVal : null)
                        onTextEdited: app.form.setField(fieldPath, text)
                        background: Rectangle {
                            radius: Theme.radiusSm
                            color: Theme.surface
                            border.width: parent.activeFocus ? 1.5 : 1
                            border.color: parent.activeFocus ? Theme.clay : Theme.ruleStrong
                            Behavior on border.color { ColorAnimation { duration: 100 } }
                        }
                    }
                }
                IntValidator { id: intVal }
                DoubleValidator { id: doubleVal }

                Component {
                    id: unsupportedComp
                    Label {
                        width: parent.width
                        text: "此参数控件暂不支持，请联系开发者完善交互定义。"
                        color: Theme.rust
                        font.pixelSize: Theme.fontXs
                        wrapMode: Text.WordWrap
                    }
                }

                Component {
                    id: passwordComp
                    TextField {
                        width: parent.width
                        implicitHeight: 40
                        leftPadding: 12
                        rightPadding: 12
                        topPadding: 8
                        bottomPadding: 8
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontMd
                        color: Theme.ink
                        echoMode: TextInput.Password
                        text: fieldValue ? String(fieldValue) : ""
                        onTextEdited: app.form.setField(fieldPath, text)
                        background: Rectangle {
                            radius: Theme.radiusSm
                            color: Theme.surface
                            border.width: parent.activeFocus ? 1.5 : 1
                            border.color: parent.activeFocus ? Theme.clay : Theme.ruleStrong
                        }
                    }
                }

                Component {
                    id: pickerComp
                    RowLayout {
                        spacing: Theme.spaceSm
                        TextField {
                            Layout.fillWidth: true
                            implicitHeight: 40
                            leftPadding: 12
                            rightPadding: 12
                            topPadding: 8
                            bottomPadding: 8
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.fontMd
                            color: Theme.ink
                            readOnly: true
                            text: fieldValue ? String(fieldValue) : ""
                            background: Rectangle {
                                radius: Theme.radiusSm
                                color: Theme.surfaceAlt
                                border.width: 1
                                border.color: Theme.ruleStrong
                            }
                        }
                        AppButton {
                            variant: "secondary"
                            text: "浏览…"
                            buttonHeight: 40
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
                        implicitHeight: 40
                        leftPadding: 12
                        rightPadding: 12
                        topPadding: 8
                        bottomPadding: 8
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontMd
                        color: Theme.ink
                        placeholderText: "多个值请用英文逗号分隔"
                        text: fieldValue ? String(fieldValue) : ""
                        onTextEdited: app.form.setField(fieldPath, text)
                        background: Rectangle {
                            radius: Theme.radiusSm
                            color: Theme.surface
                            border.width: parent.activeFocus ? 1.5 : 1
                            border.color: parent.activeFocus ? Theme.clay : Theme.ruleStrong
                        }
                    }
                }

                Component {
                    id: jsonComp
                    TextArea {
                        width: parent.width
                        implicitHeight: 96
                        leftPadding: 12
                        rightPadding: 12
                        topPadding: 10
                        bottomPadding: 10
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontMd
                        color: Theme.ink
                        text: fieldValue ? String(fieldValue) : (fieldType === "array" ? "[]" : "{}")
                        selectByMouse: true
                        onTextEdited: app.form.setField(fieldPath, text)
                        background: Rectangle {
                            radius: Theme.radiusSm
                            color: Theme.surface
                            border.width: parent.activeFocus ? 1.5 : 1
                            border.color: parent.activeFocus ? Theme.clay : Theme.ruleStrong
                        }
                    }
                }

                Component {
                    id: comboComp
                    ComboBox {
                        id: combo
                        width: parent.width
                        implicitHeight: 40
                        leftPadding: 12
                        rightPadding: 12
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontMd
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
                        indicator: Item {
                            x: width - 28
                            width: 16
                            height: parent.height
                            Label {
                                anchors.centerIn: parent
                                text: "⌄"
                                font.pixelSize: 16
                                color: Theme.stoneDark
                            }
                        }
                        background: Rectangle {
                            radius: Theme.radiusSm
                            color: Theme.surface
                            border.width: parent.activeFocus ? 1.5 : 1
                            border.color: parent.activeFocus ? Theme.clay : Theme.ruleStrong
                        }
                        popup: Popup {
                            y: parent.height + 2
                            width: parent.width
                            padding: 2
                            background: Rectangle {
                                color: Theme.surface
                                border.width: 1
                                border.color: Theme.ruleStrong
                                radius: Theme.radiusSm
                            }
                            contentItem: ListView {
                                implicitHeight: contentHeight
                                model: combo.model
                                clip: true
                                delegate: ItemDelegate {
                                    width: parent.width
                                    text: modelData
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.fontMd
                                    highlighted: combo.currentIndex === index
                                    background: Rectangle {
                                        color: highlighted ? Theme.claySoft : (hovered ? Theme.surfaceHover : Theme.surface)
                                    }
                                    contentItem: Label {
                                        text: modelData
                                        font.pixelSize: Theme.fontMd
                                        color: highlighted ? Theme.clay : Theme.ink
                                        verticalAlignment: Text.AlignVCenter
                                        leftPadding: 10
                                    }
                                }
                            }
                        }
                    }
                }

                Component {
                    id: checkboxComp
                    CheckBox {
                        text: fieldValue ? "启用" : "未启用"
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontMd
                        checked: !!fieldValue
                        onToggled: app.form.setField(fieldPath, checked)
                        indicator: Rectangle {
                            implicitWidth: 18
                            implicitHeight: 18
                            radius: Theme.radiusXs
                            border.width: 1.5
                            border.color: parent.checked ? Theme.clay : Theme.ruleStrong
                            color: parent.checked ? Theme.clay : Theme.surface
                            Label {
                                anchors.centerIn: parent
                                visible: parent.parent.checked
                                text: "✓"
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                color: Theme.surface
                            }
                        }
                        contentItem: Label {
                            text: parent.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.fontMd
                            color: Theme.ink
                            verticalAlignment: Text.AlignVCenter
                            leftPadding: 8
                        }
                    }
                }

                Component {
                    id: multichoiceComp
                    Flow {
                        width: parent.width
                        spacing: Theme.spaceMd
                        Repeater {
                            model: fieldChoices
                            delegate: CheckBox {
                                text: root.choiceLabel(String(modelData))
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.fontMd
                                checked: String(fieldValue).split(",").indexOf(String(modelData)) >= 0
                                onToggled: app.form.setChoice(fieldPath, String(modelData))
                                indicator: Rectangle {
                                    implicitWidth: 18
                                    implicitHeight: 18
                                    radius: Theme.radiusXs
                                    border.width: 1.5
                                    border.color: parent.checked ? Theme.clay : Theme.ruleStrong
                                    color: parent.checked ? Theme.clay : Theme.surface
                                    Label {
                                        anchors.centerIn: parent
                                        visible: parent.parent.checked
                                        text: "✓"
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                        color: Theme.surface
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            visible: app.form.validationError.length > 0
            color: Theme.claySoft
            radius: Theme.radiusSm
            implicitHeight: errorRow.implicitHeight + Theme.spaceMd

            RowLayout {
                id: errorRow
                anchors.fill: parent
                anchors.leftMargin: Theme.spaceMd
                anchors.rightMargin: Theme.spaceMd
                Rectangle {
                    width: 3
                    height: 16
                    color: Theme.rust
                }
                Label {
                    Layout.fillWidth: true
                    text: app.form.validationError
                    font.pixelSize: Theme.fontSm
                    color: Theme.rust
                    wrapMode: Text.WordWrap
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: Theme.spaceSm
            height: 1
            color: Theme.ruleStrong
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Theme.spaceMd
            Layout.bottomMargin: Theme.spaceXs
            spacing: Theme.spaceSm

            Label {
                Layout.fillWidth: true
                text: "将生成新文件，源 PDF 保持不变"
                font.pixelSize: Theme.fontXs
                color: Theme.stoneDark
                elide: Text.ElideRight
            }
            AppButton {
                variant: "quiet"
                text: "重置"
                buttonHeight: 40
                enabled: app.form.toolId.length > 0
                onClicked: app.resetForm()
            }
            AppButton {
                id: runButton
                variant: "primary"
                text: "运行工具"
                buttonHeight: 40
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
        case "print": return "打印"
        case "modify": return "修改内容"
        case "extract": return "复制文本"
        case "annotate": return "添加批注"
        case "fill_forms": return "填写表单"
        case "accessibility": return "无障碍读取"
        case "assemble": return "组装页面"
        case "print_high_res": return "高清打印"
        default: return value
        }
    }
}
