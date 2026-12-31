pragma Singleton
import QtQuick

// Paper & Ink — a typographic workspace for local document work.
// Palette follows Anthropic brand styling: warm paper, dark ink, clay accent.
QtObject {
    // Core surfaces
    readonly property color paper: "#FAF9F5"
    readonly property color canvas: "#F0EEE7"
    readonly property color surface: "#FFFFFF"
    readonly property color surfaceAlt: "#F5F3ED"
    readonly property color surfaceHover: "#F7EFEA"
    readonly property color rule: "#E8E6DC"
    readonly property color ruleStrong: "#D4D0C5"
    readonly property color ink: "#141413"
    readonly property color inkSecondary: "#4C4A45"
    readonly property color stone: "#B0AEA5"
    readonly property color stoneDark: "#7A776F"

    // Brand accents
    readonly property color clay: "#D97757"
    readonly property color clayHover: "#C26142"
    readonly property color claySoft: "#F9EDE7"
    readonly property color clayBorder: "#E8C0AF"
    readonly property color slate: "#6A9BCC"
    readonly property color slateSoft: "#ECF3F9"
    readonly property color moss: "#788C5D"
    readonly property color mossSoft: "#EEF2E8"
    readonly property color rust: "#B4432A"
    readonly property color rustSoft: "#FBECE7"

    // Semantic aliases
    readonly property color bg: paper
    readonly property color border: rule
    readonly property color borderStrong: ruleStrong
    readonly property color text: ink
    readonly property color textSecondary: inkSecondary
    readonly property color textMuted: stoneDark
    readonly property color accent: clay
    readonly property color accentHover: clayHover
    readonly property color accentSoft: claySoft
    readonly property color accentBorder: clayBorder
    readonly property color success: moss
    readonly property color successSoft: mossSoft
    readonly property color warning: clayHover
    readonly property color warningSoft: claySoft
    readonly property color danger: rust
    readonly property color dangerSoft: rustSoft

    // Typography — QML font.family takes a single family; Poppins/Lora are not
    // installed on this Windows host, so we use installed faces with the same
    // geometric sans / editorial serif contrast (Chinese falls back to YaHei).
    readonly property string displayFont: "Bahnschrift"
    readonly property string bodyFont: "Cambria"
    readonly property string uiFont: "Segoe UI"
    readonly property string fontFamily: uiFont

    readonly property int fontXs: 11
    readonly property int fontSm: 12
    readonly property int fontMd: 13
    readonly property int fontLg: 15
    readonly property int fontXl: 20
    readonly property int fontHero: 30

    // Rhythm
    readonly property int spaceXxs: 2
    readonly property int spaceXs: 4
    readonly property int spaceSm: 8
    readonly property int spaceMd: 12
    readonly property int spaceLg: 16
    readonly property int spaceXl: 22
    readonly property int spaceXxl: 30
    readonly property int spacePage: 36

    // Restrained radii — structure comes from alignment and rules, not rounded boxes
    readonly property int radiusXs: 2
    readonly property int radiusSm: 4
    readonly property int radiusMd: 6
    readonly property int radiusLg: 8
    readonly property int radiusPill: 999

    readonly property int headerHeight: 60
    readonly property int footerHeight: 28
    readonly property int panelPadding: 24
    readonly property int spacing: 12
    readonly property int radius: 6
    readonly property int railWidth: 76

    function riskColor(level) {
        if (level === "high" || level === "critical") return rust
        if (level === "medium") return clayHover
        return moss
    }
    function riskSoftColor(level) {
        if (level === "high" || level === "critical") return rustSoft
        if (level === "medium") return claySoft
        return mossSoft
    }
    function riskLabel(level) {
        if (level === "critical") return "严重风险"
        if (level === "high") return "高风险"
        if (level === "medium") return "需确认"
        return ""
    }
    function categoryIcon(category) {
        switch (category) {
        case "页面与文件": return "cat-pages.svg"
        case "文本与转换": return "cat-text.svg"
        case "压缩与优化": return "cat-compress.svg"
        case "检查与修复": return "cat-inspect.svg"
        case "安全与权限": return "cat-lock.svg"
        case "表单": return "cat-form.svg"
        case "OCR": return "cat-ocr.svg"
        case "批注与标记": return "cat-annotate.svg"
        case "元数据": return "cat-meta.svg"
        default: return "cat-tool.svg"
        }
    }
    function toolIcon(toolId, category) {
        var id = String(toolId || "")
        if (id.indexOf("compress") >= 0 || id.indexOf("sanitize") >= 0) return "cat-compress.svg"
        if (id.indexOf("encrypt") >= 0 || id.indexOf("decrypt") >= 0 || id.indexOf("scan_sensitive") >= 0) return "cat-lock.svg"
        if (id.indexOf("header_footer") >= 0 || id.indexOf("bates") >= 0 || id.indexOf("add_text") >= 0
            || id.indexOf("extract_text") >= 0 || id.indexOf("watermark") >= 0 || id.indexOf("add_page_numbers") >= 0) return "cat-text.svg"
        if (id.indexOf("to_images") >= 0 || id.indexOf("from_images") >= 0 || id.indexOf("to_tiff") >= 0
            || id.indexOf("extract_images") >= 0 || id.indexOf("cover_image") >= 0) return "cat-annotate.svg"
        if (id.indexOf("inspect") >= 0 || id.indexOf("structure_report") >= 0 || id.indexOf("list_fonts") >= 0
            || id.indexOf("hash") >= 0 || id.indexOf("validate") >= 0) return "cat-inspect.svg"
        if (id.indexOf("merge") >= 0 || id.indexOf("interleave") >= 0 || id.indexOf("stitch") >= 0) return "merge.svg"
        if (id.indexOf("split") >= 0 || id.indexOf("booklet") >= 0) return "split.svg"
        if (id.indexOf("rotate") >= 0 || id.indexOf("crop") >= 0 || id.indexOf("resize") >= 0) return "rotate.svg"
        if (id.indexOf("fill_form") >= 0 || id.indexOf("flatten_form") >= 0) return "cat-form.svg"
        if (id.indexOf("metadata") >= 0 || id.indexOf("attachments") >= 0) return "cat-meta.svg"
        if (id.indexOf("ocr") >= 0) return "cat-ocr.svg"
        return categoryIcon(category)
    }
}
