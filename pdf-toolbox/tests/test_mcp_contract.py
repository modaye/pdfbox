"""MCP STDIO contract, least-privilege policy and CLI/MCP consistency."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pdf_toolbox.application.invoker import AuthorizationContext
from pdf_toolbox.cli.main import build_invoker
from pdf_toolbox.mcp.server import McpPolicy, handle_request


def _call(method: str, params: dict | None = None, req_id: int = 1) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}}


def test_initialize_ping_and_notification(sample_pdf: Path):
    invoker = build_invoker()
    policy = McpPolicy()
    init = handle_request(_call("initialize"), invoker, policy)
    assert init["result"]["serverInfo"]["name"] == "pdf-toolbox"
    assert "tools" in init["result"]["capabilities"]
    assert handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"}, invoker, policy) is None
    assert handle_request(_call("ping"), invoker, policy)["result"] == {}


def test_tools_list_default_is_read_only(sample_pdf: Path):
    invoker = build_invoker()
    listed = handle_request(_call("tools/list"), invoker, McpPolicy())["result"]["tools"]
    names = {t["name"] for t in listed}
    assert names == {"pdf.inspect", "pdf.validate_structure"}
    assert all(t["annotations"]["readOnlyHint"] for t in listed)
    assert all(t["inputSchema"]["$schema"].endswith("2020-12/schema") for t in listed)


def test_tools_list_policy_escalation(sample_pdf: Path, tmp_path: Path):
    invoker = build_invoker()
    root = str(tmp_path.resolve())
    write_policy = McpPolicy((root,), allow_write=True)
    names = {t["name"] for t in handle_request(_call("tools/list"), invoker, write_policy)["result"]["tools"]}
    assert "pdf.split" in names
    assert "pdf.encrypt" not in names  # high risk still disabled

    high_policy = McpPolicy((root,), allow_write=True, allow_high_risk=True)
    names2 = {t["name"] for t in handle_request(_call("tools/list"), invoker, high_policy)["result"]["tools"]}
    assert "pdf.encrypt" in names2 and "pdf.decrypt" in names2


def test_tools_call_default_denies_write(sample_pdf: Path, tmp_path: Path):
    invoker = build_invoker()
    args = {
        "source": {"path": str(sample_pdf)},
        "ranges": "1-2",
        "output": {"directory": str(tmp_path), "conflict": "fail"},
    }
    resp = handle_request(_call("tools/call", {"name": "pdf.split", "arguments": args}), invoker, McpPolicy())
    assert resp["result"]["isError"] is True
    assert "POLICY_DENIED" in resp["result"]["content"][0]["text"]


def test_tools_call_output_root_and_overwrite_policy(sample_pdf: Path, tmp_path: Path):
    invoker = build_invoker()
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    policy = McpPolicy((str(allowed.resolve()),), allow_write=True)
    args = {
        "source": {"path": str(sample_pdf)},
        "ranges": "1-2",
        "output": {"directory": str(allowed), "conflict": "fail"},
        "name_template": "part{index}.pdf",
    }
    ok = handle_request(_call("tools/call", {"name": "pdf.split", "arguments": args}), invoker, policy)
    assert ok["result"]["isError"] is False
    result = json.loads(ok["result"]["content"][0]["text"])
    assert result["status"] == "succeeded"
    assert (allowed / "part1.pdf").exists()

    # overwrite requires explicit authorization
    args["output"]["conflict"] = "replace_with_backup"
    denied = handle_request(_call("tools/call", {"name": "pdf.split", "arguments": args}), invoker, policy)
    assert denied["result"]["isError"] is True
    assert "POLICY_DENIED" in denied["result"]["content"][0]["text"]

    # outside allowed root is denied
    outside = tmp_path / "outside"
    outside.mkdir()
    args["output"] = {"directory": str(outside), "conflict": "fail"}
    out_denied = handle_request(_call("tools/call", {"name": "pdf.split", "arguments": args}), invoker, policy)
    assert "POLICY_DENIED" in out_denied["result"]["content"][0]["text"]


def test_cli_and_mcp_share_invoker_contract(sample_pdf: Path, tmp_path: Path):
    """Same input fixture yields identical result semantics from both entrypoints."""
    invoker = build_invoker()
    cli_out = tmp_path / "cli"
    mcp_out = tmp_path / "mcp"
    cli_out.mkdir()
    mcp_out.mkdir()

    inspect_args = {"source": {"path": str(sample_pdf)}}
    cli_inspect = invoker.invoke("pdf.inspect", inspect_args, caller="cli")
    mcp_resp = handle_request(
        _call("tools/call", {"name": "pdf.inspect", "arguments": inspect_args}),
        invoker,
        McpPolicy(),
    )
    mcp_inspect = json.loads(mcp_resp["result"]["content"][0]["text"])
    assert cli_inspect.status == mcp_inspect["status"] == "succeeded"
    assert cli_inspect.payload == mcp_inspect["payload"]

    split_args = {
        "source": {"path": str(sample_pdf)},
        "ranges": "1-3,5",
        "output": {"directory": str(cli_out), "conflict": "fail"},
    }
    cli_split = invoker.invoke("pdf.split", split_args, caller="cli")
    mcp_split_args = {**split_args, "output": {"directory": str(mcp_out), "conflict": "fail"}}
    policy = McpPolicy((str(mcp_out.resolve()),), allow_write=True)
    mcp_split = json.loads(
        handle_request(
            _call("tools/call", {"name": "pdf.split", "arguments": mcp_split_args}),
            invoker,
            policy,
        )["result"]["content"][0]["text"]
    )
    assert cli_split.status == mcp_split["status"] == "succeeded"
    assert [a.page_count for a in cli_split.artifacts] == [a["page_count"] for a in mcp_split["artifacts"]] == [3, 1]
    assert [Path(a.path).name for a in cli_split.artifacts] == [Path(a["path"]).name for a in mcp_split["artifacts"]]
