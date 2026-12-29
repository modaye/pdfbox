pragma Singleton
import QtQuick

QtObject {
    // Neutral workspace surfaces: warm white panels over a quiet cool canvas.
    readonly property color bg: "#F3F5F8"
    readonly property color canvas: "#E9EDF3"
    readonly property color surface: "#FFFFFF"
    readonly property color surfaceAlt: "#F8FAFC"
    readonly property color surfaceHover: "#F1F5F9"
    readonly property color border: "#E7EBF0"
    readonly property color borderStrong: "#D6DDE6"
    readonly property color text: "#17212F"
    readonly property color textSecondary: "#526071"
    readonly property color textMuted: "#7B8795"
    readonly property color accent: "#315ECA"
    readonly property color accentHover: "#244EAF"
    readonly property color accentSoft: "#EDF3FF"
    readonly property color accentBorder: "#C9D8FA"
    readonly property color success: "#167653"
    readonly property color successSoft: "#EAF6F0"
    readonly property color warning: "#A65A14"
    readonly property color warningSoft: "#FFF4E8"
    readonly property color danger: "#B42318"
    readonly property color dangerSoft: "#FDEDEC"

    readonly property int fontXs: 11
    readonly property int fontSm: 13
    readonly property int fontMd: 14
    readonly property int fontLg: 16
    readonly property int fontXl: 20
    readonly property string fontFamily: "Segoe UI, Microsoft YaHei UI, Microsoft YaHei, sans-serif"

    readonly property int spaceXxs: 2
    readonly property int spaceXs: 4
    readonly property int spaceSm: 8
    readonly property int spaceMd: 12
    readonly property int spaceLg: 16
    readonly property int spaceXl: 20
    readonly property int spaceXxl: 26

    readonly property int radiusXs: 4
    readonly property int radiusSm: 6
    readonly property int radiusMd: 8
    readonly property int radiusLg: 10
    readonly property int radiusPill: 999

    readonly property int headerHeight: 54
    readonly property int footerHeight: 26
    readonly property int panelPadding: 16
    readonly property int spacing: 8
    readonly property int radius: 8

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
        if (level === "critical") return "严重风险"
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
        case "OCR": return "识"
        case "批注与标记": return "注"
        case "元数据": return "元"
        default: return "PDF"
        }
    }
}
