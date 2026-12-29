import QtQuick
import QtQuick.Controls.Material
import QtQuick.Controls
import QtQuick.Layouts
import Toolbox.UI 1.0
import "../components"

Rectangle {
    id: root
    color: Theme.bg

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
                Layout.leftMargin: Theme.spaceXxl
                Layout.rightMargin: Theme.spaceXxl
                Layout.topMargin: Theme.spaceXl
                Layout.bottomMargin: Theme.spaceLg
                spacing: Theme.spaceXxs

                Label {
                    text: "工作台"
                    font.pixelSize: 24
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Label {
                    text: "本地优先 · 离线可用 · 文件只在本机处理"
                    font.pixelSize: Theme.fontSm
                    color: Theme.textMuted
                }
            }

            // ---- Drop / open zone ----
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spaceXxl
                Layout.rightMargin: Theme.spaceXxl
                Layout.bottomMargin: Theme.spaceLg
                implicitHeight: 116
                radius: Theme.radiusLg
                color: Theme.surface
                border.width: 1
                border.color: dropMouse.containsMouse ? Theme.accentBorder : Theme.border

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Theme.spaceXl
                    anchors.rightMargin: Theme.spaceXl
                    spacing: Theme.spaceLg

                    Rectangle {
                        width: 52
                        height: 52
                        radius: 14
                        color: Theme.accentSoft
                        Icon {
                            anchors.centerIn: parent
                            source: Qt.resolvedUrl("../icons/file-text.svg")
                            size: 24
                            color: Theme.accent
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Theme.spaceXxs
                        Label {
                            text: app.pdf.documentPath.length > 0 ? "已打开文档" : "打开或拖入 PDF 开始"
                            font.pixelSize: Theme.fontLg
                            font.weight: Font.DemiBold
                            color: Theme.text
                        }
                        Label {
                            Layout.fillWidth: true
                            text: app.pdf.documentPath.length > 0
                                  ? (app.pdf.title || app.pdf.documentPath)
                                  : "把文件拖到窗口任意位置，或点击右侧按钮选择本地文件"
                            font.pixelSize: Theme.fontSm
                            color: Theme.textSecondary
                            elide: Text.ElideMiddle
                        }
                        Label {
                            visible: app.pdf.documentPath.length > 0
                            text: app.pdf.documentPath
                            font.pixelSize: Theme.fontXs
                            color: Theme.textMuted
                            elide: Text.ElideMiddle
                            Layout.fillWidth: true
                        }
                    }

                    Button {
                        visible: app.pdf.documentPath.length > 0
                        flat: true
                        text: "继续查看"
                        onClicked: root.openDocumentRequested(app.pdf.documentPath)
                    }

                    Button {
                        text: "打开 PDF"
                        highlighted: true
                        onClicked: root.pickFileRequested()
                    }
                }

                MouseArea {
                    id: dropMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.NoButton
                }
            }

            // ---- Quick actions ----
            SectionCard {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spaceXxl
                Layout.rightMargin: Theme.spaceXxl
                Layout.bottomMargin: Theme.spaceLg
                title: "常用操作"
                subtitle: "选择一个任务快速开始"
                icon: Qt.resolvedUrl("../icons/tools.svg")

                GridLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Theme.spaceXs
                    columns: 3
                    columnSpacing: Theme.spaceMd
                    rowSpacing: Theme.spaceMd

                    Repeater {
                        model: root.quickTools
                        delegate: Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 76
                            radius: Theme.radiusMd
                            color: quickMouse.containsMouse ? Theme.accentSoft : Theme.surfaceAlt
                            border.width: 1
                            border.color: quickMouse.containsMouse ? Theme.accentBorder : Theme.border
                            Behavior on color { ColorAnimation { duration: 90 } }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: Theme.spaceMd
                                anchors.rightMargin: Theme.spaceMd
                                spacing: Theme.spaceMd

                                Rectangle {
                                    width: 36
                                    height: 36
                                    radius: 10
                                    color: quickMouse.containsMouse ? Theme.surface : Theme.surface
                                    border.width: 1
                                    border.color: quickMouse.containsMouse ? Theme.accentBorder : Theme.border
                                    Icon {
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/" + modelData.icon)
                                        size: 18
                                        color: Theme.accent
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Label {
                                        Layout.fillWidth: true
                                        text: root.toolTitle(modelData.id)
                                        font.pixelSize: Theme.fontSm
                                        font.weight: Font.DemiBold
                                        color: Theme.text
                                        elide: Text.ElideRight
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: modelData.hint
                                        font.pixelSize: Theme.fontXs
                                        color: Theme.textMuted
                                        elide: Text.ElideRight
                                    }
                                }

                                Icon {
                                    source: Qt.resolvedUrl("../icons/chevron-right.svg")
                                    size: 16
                                    color: quickMouse.containsMouse ? Theme.accent : Theme.borderStrong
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
                Layout.leftMargin: Theme.spaceXxl
                Layout.rightMargin: Theme.spaceXxl
                Layout.bottomMargin: Theme.spaceLg
                title: "最近文档"
                subtitle: "本次会话打开过的文件"
                icon: Qt.resolvedUrl("../icons/folder.svg")

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Theme.spaceXs
                    spacing: Theme.spaceSm
                    visible: app.recent.count > 0

                    Repeater {
                        model: app.recent
                        delegate: Rectangle {
                            visible: index < 5
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 58 : 0
                            radius: Theme.radiusMd
                            color: recentMouse.containsMouse ? Theme.accentSoft : Theme.surfaceAlt
                            border.width: 1
                            border.color: recentMouse.containsMouse ? Theme.accentBorder : Theme.border
                            Behavior on color { ColorAnimation { duration: 90 } }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: Theme.spaceMd
                                anchors.rightMargin: Theme.spaceMd
                                spacing: Theme.spaceMd

                                Rectangle {
                                    width: 32
                                    height: 32
                                    radius: 9
                                    color: Theme.surface
                                    border.width: 1
                                    border.color: Theme.border
                                    Icon {
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/file-text.svg")
                                        size: 16
                                        color: Theme.accent
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Label {
                                        Layout.fillWidth: true
                                        text: model.title
                                        font.pixelSize: Theme.fontSm
                                        font.weight: Font.DemiBold
                                        color: Theme.text
                                        elide: Text.ElideMiddle
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: model.directory
                                        font.pixelSize: Theme.fontXs
                                        color: Theme.textMuted
                                        elide: Text.ElideMiddle
                                    }
                                }
                                Icon {
                                    source: Qt.resolvedUrl("../icons/chevron-right.svg")
                                    size: 16
                                    color: recentMouse.containsMouse ? Theme.accent : Theme.borderStrong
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
                    glyph: "文"
                    title: "还没有打开过文档"
                    hint: "打开或拖入 PDF 后，这里会保留本次会话的访问记录"
                }
            }

            // ---- Recent tasks ----
            SectionCard {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.spaceXxl
                Layout.rightMargin: Theme.spaceXxl
                Layout.bottomMargin: Theme.spaceXxl
                title: "最近任务"
                subtitle: app.tasks.runningCount > 0
                          ? app.tasks.runningCount + " 个运行中"
                          : app.tasks.tasks.count + " 条记录"
                icon: Qt.resolvedUrl("../icons/clock.svg")

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Theme.spaceXs
                    spacing: Theme.spaceSm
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
                    glyph: "任"
                    title: "还没有任务记录"
                    hint: "运行任意工具后，进度与产物会出现在这里"
                }

                Button {
                    Layout.fillWidth: true
                    flat: true
                    text: "查看全部任务"
                    onClicked: root.openAllTasksRequested()
                }
            }
        }
    }
}
