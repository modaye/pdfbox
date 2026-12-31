import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.paper

    signal pickFileRequested()
    signal openToolRequested(string toolId)
    signal openDocumentRequested(string path)
    signal openAllTasksRequested()

    readonly property var quickTools: [
        {"id": "pdf.rotate", "icon": "rotate.svg", "hint": "按角度旋转选中页面"},
        {"id": "pdf.split", "icon": "split.svg", "hint": "按页拆分或提取页面"},
        {"id": "pdf.merge", "icon": "merge.svg", "hint": "把多个 PDF 合并为一个"},
        {"id": "pdf.compress_lossless", "icon": "compress.svg", "hint": "无损压缩减小体积"},
        {"id": "pdf.encrypt", "icon": "lock.svg", "hint": "添加密码与权限限制"},
        {"id": "pdf.inspect", "icon": "inspect.svg", "hint": "查看结构与元数据"}
    ]

    function toolTitle(id) {
        for (var i = 0; i < app.catalog.rowCount(); i++) {
            var idx = app.catalog.index(i, 0)
            if (app.catalog.data(idx, Qt.UserRole + 1) === id) {
                return app.catalog.data(idx, Qt.UserRole + 2) || id
            }
        }
        return id
    }

    ScrollView {
        anchors.fill: parent
        clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            width: parent.width
            spacing: 0

            ColumnLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spacePage
                Layout.rightMargin: Theme.spacePage
                Layout.topMargin: Theme.spaceXxl
                Layout.bottomMargin: Theme.spaceXl
                spacing: Theme.spaceXs

                Label {
                    text: "工作台"
                    font.family: Theme.displayFont
                    font.pixelSize: Theme.fontHero
                    font.weight: Font.Bold
                    color: Theme.ink
                }
                Label {
                    text: "本地优先 · 离线可用 · 文件只在本机处理"
                    font.family: Theme.bodyFont
                    font.pixelSize: Theme.fontMd
                    color: Theme.stoneDark
                }
            }

            // ---- Paper entry ----
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spacePage
                Layout.rightMargin: Theme.spacePage
                Layout.bottomMargin: Theme.spacePage
                implicitHeight: 112
                color: Theme.surface
                border.width: 1
                border.color: Theme.ruleStrong

                Rectangle {
                    anchors.left: parent.left
                    width: 3
                    height: parent.height
                    color: app.pdf.documentPath.length > 0 ? Theme.moss : Theme.clay
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Theme.spaceXl
                    anchors.rightMargin: Theme.spaceXl
                    spacing: Theme.spaceXl

                    Rectangle {
                        width: 48
                        height: 48
                        radius: Theme.radiusSm
                        color: Theme.claySoft
                        Icon {
                            anchors.centerIn: parent
                            source: Qt.resolvedUrl("../icons/file-text.svg")
                            size: 22
                            color: Theme.clay
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        Label {
                            text: app.pdf.documentPath.length > 0 ? "当前文档" : "打开或拖入 PDF 开始"
                            font.family: Theme.displayFont
                            font.pixelSize: Theme.fontLg
                            font.weight: Font.DemiBold
                            color: Theme.ink
                        }
                        Label {
                            Layout.fillWidth: true
                            text: app.pdf.documentPath.length > 0
                                  ? (app.pdf.title || app.pdf.documentPath)
                                  : "把文件拖到窗口任意位置，或点击右侧按钮选择本地文件"
                            font.pixelSize: Theme.fontMd
                            color: Theme.inkSecondary
                            elide: Text.ElideMiddle
                        }
                        Label {
                            visible: app.pdf.documentPath.length > 0
                            text: app.pdf.documentPath
                            font.pixelSize: Theme.fontXs
                            color: Theme.stoneDark
                            elide: Text.ElideMiddle
                            Layout.fillWidth: true
                        }
                    }

                    AppButton {
                        visible: app.pdf.documentPath.length > 0
                        variant: "quiet"
                        text: "继续查看"
                        onClicked: root.openDocumentRequested(app.pdf.documentPath)
                    }

                    AppButton {
                        variant: "primary"
                        text: app.pdf.documentPath.length > 0 ? "换一个文件" : "打开 PDF"
                        onClicked: root.pickFileRequested()
                    }
                }
            }

            // ---- Quick actions as a typographic directory ----
            SectionCard {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spacePage
                Layout.rightMargin: Theme.spacePage
                Layout.bottomMargin: Theme.spaceXxl
                title: "常用操作"
                subtitle: "按任务快速开始，不会修改源文件"

                GridLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Theme.spaceSm
                    columns: 3
                    columnSpacing: Theme.spaceLg
                    rowSpacing: 0

                    Repeater {
                        model: root.quickTools
                        delegate: Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 70
                            color: quickMouse.containsMouse ? Theme.surfaceHover : "transparent"

                            Rectangle {
                                anchors.top: parent.top
                                width: parent.width
                                height: 1
                                color: Theme.rule
                            }
                            Rectangle {
                                anchors.bottom: parent.bottom
                                width: parent.width
                                height: 1
                                color: Theme.rule
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: Theme.spaceSm
                                anchors.rightMargin: Theme.spaceSm
                                spacing: Theme.spaceMd

                                Icon {
                                    Layout.preferredWidth: 20
                                    Layout.preferredHeight: 20
                                    source: Qt.resolvedUrl("../icons/" + modelData.icon)
                                    size: 20
                                    color: quickMouse.containsMouse ? Theme.clay : Theme.inkSecondary
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Label {
                                        Layout.fillWidth: true
                                        text: root.toolTitle(modelData.id)
                                        font.pixelSize: Theme.fontMd
                                        font.weight: Font.DemiBold
                                        color: Theme.ink
                                        elide: Text.ElideRight
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: modelData.hint
                                        font.pixelSize: Theme.fontXs
                                        color: Theme.stoneDark
                                        elide: Text.ElideRight
                                    }
                                }

                                Label {
                                    visible: quickMouse.containsMouse
                                    text: "›"
                                    font.pixelSize: 18
                                    color: Theme.clay
                                }
                            }

                            MouseArea {
                                id: quickMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.openToolRequested(modelData.id)
                            }
                        }
                    }
                }
            }

            // ---- Recent documents ----
            SectionCard {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spacePage
                Layout.rightMargin: Theme.spacePage
                Layout.bottomMargin: Theme.spaceXxl
                title: "最近文档"
                subtitle: "本次会话打开过的文件"

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Theme.spaceXs
                    spacing: 0
                    visible: app.recent.count > 0

                    Repeater {
                        model: app.recent
                        delegate: Rectangle {
                            visible: index < 5
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 54 : 0
                            color: recentMouse.containsMouse ? Theme.surfaceHover : "transparent"

                            Rectangle {
                                anchors.bottom: parent.bottom
                                width: parent.width
                                height: 1
                                color: Theme.rule
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: Theme.spaceSm
                                anchors.rightMargin: Theme.spaceSm
                                spacing: Theme.spaceMd

                                Icon {
                                    source: Qt.resolvedUrl("../icons/file-text.svg")
                                    size: 18
                                    color: recentMouse.containsMouse ? Theme.clay : Theme.stoneDark
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Label {
                                        Layout.fillWidth: true
                                        text: model.title
                                        font.pixelSize: Theme.fontMd
                                        font.weight: Font.Medium
                                        color: Theme.ink
                                        elide: Text.ElideMiddle
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: model.directory
                                        font.pixelSize: Theme.fontXs
                                        color: Theme.stoneDark
                                        elide: Text.ElideMiddle
                                    }
                                }
                                Label {
                                    visible: recentMouse.containsMouse
                                    text: "›"
                                    font.pixelSize: 18
                                    color: Theme.clay
                                }
                            }

                            MouseArea {
                                id: recentMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.openDocumentRequested(model.path)
                            }
                        }
                    }
                }

                EmptyState {
                    visible: app.recent.count === 0
                    Layout.alignment: Qt.AlignHCenter
                    Layout.topMargin: Theme.spaceMd
                    Layout.bottomMargin: Theme.spaceMd
                    glyph: "页面与文件"
                    title: "还没有打开过文档"
                    hint: "打开或拖入 PDF 后，这里会保留本次会话的访问记录"
                }
            }

            // ---- Recent tasks ----
            SectionCard {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spacePage
                Layout.rightMargin: Theme.spacePage
                Layout.bottomMargin: Theme.spacePage
                title: "最近任务"
                subtitle: app.tasks.runningCount > 0
                          ? app.tasks.runningCount + " 个进行中"
                          : app.tasks.tasks.count + " 条记录"

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Theme.spaceXs
                    spacing: 0
                    visible: app.tasks.tasks.count > 0

                    Repeater {
                        model: app.tasks.tasks
                        delegate: TaskCard {
                            visible: index < 3
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? implicitHeight : 0
                            compact: true
                            toolId: model.toolId
                            status: model.status
                            detail: model.detail
                            artifactsJson: model.artifactsJson
                        }
                    }
                }

                EmptyState {
                    visible: app.tasks.tasks.count === 0
                    Layout.alignment: Qt.AlignHCenter
                    Layout.topMargin: Theme.spaceMd
                    Layout.bottomMargin: Theme.spaceMd
                    glyph: "检查与修复"
                    title: "还没有任务记录"
                    hint: "运行任意工具后，进度与产物会出现在这里"
                }

                AppButton {
                    Layout.topMargin: Theme.spaceSm
                    variant: "quiet"
                    text: "查看全部任务"
                    onClicked: root.openAllTasksRequested()
                }
            }
        }
    }
}
