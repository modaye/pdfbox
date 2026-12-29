"""Generate templates/TOOL_INTERACTION_MAP.csv for all 294 checklist items.

Every catalog ref gets a UI template (one of the 8 tool templates or one of the
4 workspace surfaces). Registered tools reuse their declared InteractionProfile
so the CSV can never disagree with the runtime contract.
"""
from __future__ import annotations

import csv
from pathlib import Path

from pdf_toolbox.application.interaction import ALL_MAPPING_TEMPLATES, PROFILES

ROOT = Path(__file__).resolve().parents[1]
TRACE_CSV = ROOT / "templates" / "TOOL_CATALOG_TRACEABILITY.csv"
OUT_CSV = ROOT / "templates" / "TOOL_INTERACTION_MAP.csv"

EXPLICIT: dict[str, str] = {
    "P-01": "multi_file_queue",
    "P-10": "shell",
    "P-32": "task_center",
    "M-05": "document_workspace",
    "S-21": "inspection",
    "S-22": "task_center",
    "Z-09": "inspection",
    "Z-10": "batch_workspace",
    "U-03": "task_center",
    "U-10": "task_center",
}


def _has(title: str, *keywords: str) -> bool:
    return any(k in title for k in keywords)


def classify(ref: str, title: str, domain: str, stable_tool_id: str) -> str:
    if stable_tool_id and stable_tool_id in PROFILES:
        return PROFILES[stable_tool_id].template
    if ref in EXPLICIT:
        return EXPLICIT[ref]

    if domain == "V":
        return "document_workspace"
    if domain == "U":
        if _has(title, "任务", "进度", "通知", "审计", "历史"):
            return "task_center"
        if _has(title, "批量"):
            return "batch_workspace"
        return "shell"
    if domain == "B":
        if _has(title, "CLI", "REST", "MCP", "SDK", "脚本", "扩展", "插件"):
            return "shell"
        return "batch_workspace"
    if domain in ("E", "A"):
        return "visual_editor"
    if domain == "C":
        return "conversion"
    if domain == "I":
        if _has(title, "合并"):
            return "multi_file_queue"
        if _has(title, "批量"):
            return "batch_workspace"
        return "conversion"
    if domain == "O":
        return "recognition"
    if domain == "S":
        return "security_workflow"
    if domain == "P":
        if _has(title, "合并"):
            return "multi_file_queue"
        if _has(title, "裁剪", "页码", "编号", "页眉", "页脚", "背景"):
            return "visual_editor"
        if _has(title, "一致性检查"):
            return "inspection"
        if _has(title, "调整页面尺寸", "N-up", "小册子", "拼接", "页面标签", "设置"):
            return "simple_form"
        return "page_selection"
    if domain == "Z":
        if _has(title, "批量"):
            return "batch_workspace"
        if _has(title, "报告", "对比"):
            return "inspection"
        return "simple_form"
    if domain == "F":
        if _has(title, "编辑器", "新增", "属性编辑", "排列", "模板库", "自动检测"):
            return "visual_editor"
        if _has(title, "批量"):
            return "batch_workspace"
        return "simple_form"
    if domain == "M":
        if _has(title, "查看", "信息", "报告", "清单", "检查", "预览"):
            return "inspection"
        if _has(title, "批量"):
            return "batch_workspace"
        return "simple_form"
    if domain == "Q":
        if _has(title, "修复", "恢复", "配置"):
            return "simple_form"
        if _has(title, "批量"):
            return "batch_workspace"
        return "inspection"
    if domain == "R":
        if _has(title, "队列", "进度"):
            return "task_center"
        if _has(title, "图片", "PNG"):
            return "conversion"
        return "simple_form"
    if domain == "X":
        if _has(title, "OCR", "识别", "语义", "索引", "摘要", "翻译"):
            return "recognition"
        if _has(title, "转换", "提取", "拼版"):
            return "conversion"
        if _has(title, "服务端", "SDK", "脚本", "扩展"):
            return "shell"
        if _has(title, "合规", "审计", "取证", "版权"):
            return "security_workflow"
        return "simple_form"
    return "simple_form"


def build_rows() -> list[dict[str, str]]:
    with TRACE_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        source = list(csv.DictReader(handle))
    rows: list[dict[str, str]] = []
    for item in source:
        ref = item["catalog_ref"]
        domain = item["domain"]
        title = item["tool_title"]
        stable_id = item.get("stable_tool_id", "")
        template = classify(ref, title, domain, stable_id)
        if template not in ALL_MAPPING_TEMPLATES:
            raise ValueError(f"{ref}: invalid template {template!r}")
        rows.append(
            {
                "catalog_ref": ref,
                "title": title,
                "domain": domain,
                "priority": item.get("priority", ""),
                "stable_tool_id": stable_id,
                "template": template,
                "implemented": "yes" if stable_id else "no",
            }
        )
    return rows


def main() -> int:
    rows = build_rows()
    fieldnames = [
        "catalog_ref",
        "title",
        "domain",
        "priority",
        "stable_tool_id",
        "template",
        "implemented",
    ]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["template"]] = counts.get(row["template"], 0) + 1
    print(f"wrote {len(rows)} rows to {OUT_CSV}")
    for name in ALL_MAPPING_TEMPLATES:
        print(f"  {name}: {counts.get(name, 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
