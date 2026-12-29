pragma Singleton
import QtQuick

QtObject {
    // ---- Palette (light) ----
    readonly property color bg: "#f1f3f6"
    readonly property color canvas: "#e6eaf0"
    readonly property color surface: "#ffffff"
    readonly property color surfaceAlt: "#f7f9fc"
    readonly property color surfaceHover: "#eff3f9"
    readonly property color border: "#e4e7ec"
    readonly property color borderStrong: "#d2d8e0"
    readonly property color text: "#101828"
    readonly property color textSecondary: "#475467"
    readonly property color textMuted: "#667085"
    readonly property color accent: "#2563eb"
    readonly property color accentHover: "#1d4ed8"
    readonly property color accentSoft: "#eaf1ff"
    readonly property color accentBorder: "#bcd2ff"
    readonly property color success: "#12805c"
    readonly property color successSoft: "#e7f6ef"
    readonly property color warning: "#b54708"
    readonly property color warningSoft: "#fef3e6"
    readonly property color danger: "#b42318"
    readonly property color dangerSoft: "#fdecea"

    // ---- Typography ----
    readonly property int fontXs: 11
    readonly property int fontSm: 12
    readonly property int fontMd: 13
    readonly property int fontLg: 15
    readonly property int fontXl: 18
    readonly property string fontFamily: "Segoe UI, Microsoft YaHei UI, Microsoft YaHei, sans-serif"

    // ---- Spacing scale ----
    readonly property int spaceXxs: 2
    readonly property int spaceXs: 4
    readonly property int spaceSm: 8
    readonly property int spaceMd: 12
    readonly property int spaceLg: 16
    readonly property int spaceXl: 20
    readonly property int spaceXxl: 24

    // ---- Shape ----
    readonly property int radiusXs: 4
    readonly property int radiusSm: 6
    readonly property int radiusMd: 8
    readonly property int radiusLg: 12
    readonly property int radiusPill: 999

    // ---- Layout ----
    readonly property int headerHeight: 56
    readonly property int footerHeight: 28
    readonly property int panelPadding: 16
    readonly property int spacing: 8
    readonly property int radius: 8

    // ---- Risk levels ----
    function riskColor(level) {
        if (level === "high" || level === "critical") return danger
        if (level === "medium") return warning
        return success
    }
    function riskSoftColor(level) {
        if (level === "high" || level === "critical") return dangerSoft
        if (level === "medium") return warningSoft
        return successSoft
    }
    function riskLabel(level) {
        if (level === "critical") return "严重"
        if (level === "high") return "高风险"
        if (level === "medium") return "中风险"
        return "低风险"
    }
    function categoryGlyph(category) {
        switch (category) {
        case "页面与文件": return "页"
        case "文本与转换": return "文"
        case "压缩与优化": return "压"
        case "检查与修复": return "检"
        case "安全与权限": return "安"
        case "表单": return "表"
        case "OCR": return "O"
        case "批注与标记": return "批"
        case "元数据": return "元"
        default: return "工"
        }
    }
}
