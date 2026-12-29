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
    "C-05": "阅读顺序切换待版面分析引擎",
    "F-01": "中文与多行字段值已验证，中文外观渲染待视觉回归",
    "F-02": "复选框与下拉已验证，单选按钮组待补回归",
}
MANUAL_STATUS = {
    "P-10": ("partial", "UndoStack 命令模式基础层已落地，待 M1 与 TaskStore/UI 集成"),
}


def main() -> None:
    registry = build_registry()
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
        row["engine_candidates"] = "pypdf" if tool.output_kind == "text" else "pypdf|pypdfium2"
        row["preservation_requirements"] = tool.requirements.preservation_policy
        row["mcp_exposure"] = "read_only" if not tool.policy.writes_files else "write_output_root"
        row["test_corpus_ids"] = "synthetic-6p-001"
        if row["catalog_ref"] in PARTIAL:
            row["acceptance_status"] = "partial"
            row["notes"] = PARTIAL[row["catalog_ref"]]
        else:
            row["acceptance_status"] = "accepted"
            row["notes"] = "8 Operations / 1 pypdf Adapter"

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    accepted = sum(1 for r in rows if r["acceptance_status"] == "accepted")
    partial = sum(1 for r in rows if r["acceptance_status"] == "partial")
    print(f"synced {len(by_ref)} tools -> {len(rows)} rows | accepted={accepted} partial={partial}")


if __name__ == "__main__":
    main()
