"""Unified CLI sharing ToolInvoker with all other entrypoints."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pdf_toolbox.application.invoker import AuthorizationContext, ToolInvoker
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def build_invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pdf-tool")
    sub = parser.add_subparsers(dest="command", required=True)

    tools_p = sub.add_parser("tools")
    tools_sub = tools_p.add_subparsers(dest="tools_command", required=True)
    tools_sub.add_parser("list")
    desc_p = tools_sub.add_parser("describe")
    desc_p.add_argument("tool_id")
    desc_p.add_argument("--schema", action="store_true")

    run_p = sub.add_parser("run")
    run_p.add_argument("tool_id")
    run_p.add_argument("--params", required=True, help="path to JSON params file")
    run_p.add_argument("--allow-overwrite", action="store_true")
    run_p.add_argument("--json", action="store_true")

    doctor_p = sub.add_parser("doctor")
    doctor_p.add_argument("--json", action="store_true")

    mcp_p = sub.add_parser("mcp", help="start local MCP STDIO server")
    mcp_p.add_argument("--allowed-output-root", action="append", default=[])
    mcp_p.add_argument("--allow-write", action="store_true")
    mcp_p.add_argument("--allow-high-risk", action="store_true")
    mcp_p.add_argument("--allow-overwrite", action="store_true")

    args = parser.parse_args(argv)
    invoker = build_invoker()

    if args.command == "tools" and args.tools_command == "list":
        data = [
            {
                "id": t.id,
                "title": t.title,
                "version": t.version,
                "catalog_refs": list(t.catalog_refs),
                "writes_files": t.policy.writes_files,
            }
            for t in invoker.registry.list()
        ]
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    if args.command == "tools" and args.tools_command == "describe":
        tool = invoker.registry.get(args.tool_id)
        out = {
            "id": tool.id,
            "version": tool.version,
            "title": tool.title,
            "description": tool.description,
            "catalog_refs": list(tool.catalog_refs),
            "policy": vars(tool.policy),
        }
        if args.schema:
            out["inputSchema"] = tool.json_schema()
            out["uiSchema"] = dict(tool.ui_schema)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "doctor":
        adapters = [
            {"engine_id": a.engine_id, "engine_version": a.engine_version,
             "operations": sorted(a.get_capabilities().operations)}
            for a in invoker.router.list_adapters()
        ]
        out = {"status": "ok", "python": sys.version.split()[0], "engines": adapters}
        print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else json.dumps(out, ensure_ascii=False))
        return 0

    if args.command == "mcp":
        from pdf_toolbox.mcp.server import McpPolicy, serve_stdio

        policy = McpPolicy(
            allowed_output_roots=tuple(str(Path(r).resolve()) for r in args.allowed_output_root),
            allow_write=args.allow_write,
            allow_high_risk=args.allow_high_risk,
            allow_overwrite=args.allow_overwrite,
        )
        serve_stdio(invoker, policy)
        return 0

    if args.command == "run":
        try:
            params = json.loads(Path(args.params).read_text(encoding="utf-8"))
            result = invoker.invoke(
                args.tool_id,
                params,
                caller="cli",
                authorization=AuthorizationContext(allow_overwrite=args.allow_overwrite),
            )
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
            return 0
        except Exception as exc:
            payload = {"code": getattr(exc, "code", "INTERNAL_ERROR"), "safe_message": str(exc)}
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                print(f"[{payload['code']}] {payload['safe_message']}", file=sys.stderr)
            return 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
