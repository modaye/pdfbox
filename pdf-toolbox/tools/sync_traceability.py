"""Sync implemented ToolDefinitions into the 294-row traceability CSV.

Keeps catalog_ref <-> stable_tool_id, operations, policy and acceptance status
consistent with code instead of relying on manual edits.
"""
from __future__ import annotations

import csv
from pathlib import Path

from pdf_toolbox.tools import build_registry

REPO = Path(__file__).resolve().parents[1]
CSV_PATH = REPO / "templates" / "TOOL_CATALOG_TRACEABILITY.csv"

PARTIAL = {
    "P-04": "缺缩略图多选与撤销栈（待 P-10/UI）",
    "P-06": "重排引擎与 pdf.reorder 已落地，缩略图拖拽交互待 UI（P2）",
    "P-08": "裁剪引擎与 pdf.crop 已落地，可视化选区交互待 UI（P3）",
    "M-02": "Info 字典读写与清空已落地，XMP 属性编辑待 pikepdf 适配器",
    "F-01": "中文与多行字段值已验证，中文外观渲染待视觉回归",
    "F-02": "复选框与下拉已验证，单选按钮组待补回归",
    "E-01": "文字叠加引擎与 pdf.add_text 已落地（中文渲染/换行已验证），Qt 生成的 ToUnicode 会把部分汉字映射为康熙部首码位（复制/搜索需 NFKC 归一化），拖动定位交互待 UI",
    "E-02": "图片叠加引擎与 pdf.add_image 已落地（定位/等比/旋转/透明度已验证），拖动定位交互待 UI",
    "M-10": "pdf.add_attachments / pdf.extract_attachments 已落地（添加、提取、往返保留），重命名与删除待后续补充",
    "C-16": "pdf.extract_attachments 已支持导出内嵌附件（ZIP），内嵌字体文件导出待后续补充（字体清单见 M-04 / pdf.list_fonts）",
    "P-24": "pdf.header_footer 已支持文字/变量/奇偶页不同/跳过首页/页范围，图片页眉页脚待后续补充",
}
MANUAL_STATUS = {
    "P-10": ("partial", "UndoStack 命令模式基础层已落地，待 M1 与 TaskStore/UI 集成"),
    "S-08": ("partial", "pdf.structure_report 已输出加密算法（AES-256/RC4 等）与权限位；独立加密检测工具待补"),
    "Q-09": ("partial", "pdf.structure_report 已输出权限矩阵；独立合规检查规则待补"),
}


def main() -> None:
    registry = build_registry()
    tool_count = len(registry.list())
    operation_count = len({next(iter(t.requirements.operations)) for t in registry.list()})
    summary = f"{operation_count} Operations / {tool_count} Tools / 1 pypdf Adapter"
    by_ref = {
        ref: tool
        for tool in registry.list()
        for ref in tool.catalog_refs
    }
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)

    for row in rows:
        if row["catalog_ref"] in MANUAL_STATUS:
            status, note = MANUAL_STATUS[row["catalog_ref"]]
            row["acceptance_status"] = status
            row["notes"] = note
        tool = by_ref.get(row["catalog_ref"])
        if tool is None:
            continue
        row["stable_tool_id"] = tool.id
        row["operations"] = next(iter(tool.requirements.operations))
        row["input_schema_version"] = str(tool.schema_version)
        row["risk_level"] = tool.policy.risk_level
        row["engine_candidates"] = "pypdf" if tool.output_kind == "text" else (
            "pypdfium2|qt" if tool.output_kind == "images" else "pypdf|pypdfium2"
        )
        row["preservation_requirements"] = tool.requirements.preservation_policy
        row["mcp_exposure"] = "read_only" if not tool.policy.writes_files else "write_output_root"
        row["test_corpus_ids"] = "synthetic-6p-001"
        if row["catalog_ref"] in PARTIAL:
            row["acceptance_status"] = "partial"
            row["notes"] = PARTIAL[row["catalog_ref"]]
        else:
            row["acceptance_status"] = "accepted"
            row["notes"] = summary

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    accepted = sum(1 for r in rows if r["acceptance_status"] == "accepted")
    partial = sum(1 for r in rows if r["acceptance_status"] == "partial")
    print(f"synced {len(by_ref)} tools -> {len(rows)} rows | accepted={accepted} partial={partial}")


if __name__ == "__main__":
    main()
