"""Minimal MCP STDIO server (JSON-RPC 2.0) with least-privilege policy.

Implements initialize / notifications/initialized / ping / tools/list / tools/call.
Tool schemas come from ToolRegistry and every call goes through the same
ToolInvoker used by GUI and CLI. MCP annotations are hints only; authorization
is enforced by PolicyEngine/AuthorizationContext on the invoker.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from pdf_toolbox.application.invoker import AuthorizationContext, ToolInvoker
from pdf_toolbox.application.registry import ToolDefinition
from pdf_toolbox.domain.errors import ToolError

PROTOCOL_VERSION = "2024-11-05"


@dataclass(frozen=True)
class McpPolicy:
    allowed_output_roots: tuple[str, ...] = ()
    allow_write: bool = False
    allow_high_risk: bool = False
    allow_overwrite: bool = False

    def permits(self, tool: ToolDefinition) -> bool:
        if tool.policy.writes_files:
            if not self.allow_write or not self.allowed_output_roots:
                return False
        if tool.policy.risk_level in ("high", "critical") and not self.allow_high_risk:
            return False
        return True

    def authorization(self) -> AuthorizationContext:
        return AuthorizationContext(
            allow_overwrite=self.allow_overwrite,
            offline=True,
            allowed_output_roots=self.allowed_output_roots,
        )


def tool_descriptor(tool: ToolDefinition) -> dict[str, Any]:
    return {
        "name": tool.id,
        "description": tool.description,
        "inputSchema": tool.json_schema(),
        "annotations": {
            "readOnlyHint": not tool.policy.writes_files,
            "destructiveHint": tool.policy.may_overwrite,
            "openWorldHint": False,
            "title": tool.title,
        },
    }


def _error(message: str, code: int = -32603) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": None, "error": {"code": code, "message": message}}


def handle_request(
    request: Mapping[str, Any],
    invoker: ToolInvoker,
    policy: McpPolicy,
) -> dict[str, Any] | None:
    """Handle one JSON-RPC message. Returns None for notifications."""
    method = request.get("method")
    req_id = request.get("id")
    params = request.get("params") or {}

    if method == "notifications/initialized":
        return None

    def result(payload: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": payload}

    if method == "initialize":
        return result(
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "pdf-toolbox", "version": "0.0.1"},
            }
        )
    if method == "ping":
        return result({})
    if method == "tools/list":
        tools = [
            tool_descriptor(t)
            for t in invoker.registry.list()
            if policy.permits(t)
        ]
        return result({"tools": tools})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            tool = invoker.registry.get(name)
        except KeyError:
            return result(
                {
                    "content": [{"type": "text", "text": f"[POLICY_DENIED] unknown tool: {name}"}],
                    "isError": True,
                }
            )
        if not policy.permits(tool):
            return result(
                {
                    "content": [{"type": "text", "text": f"[POLICY_DENIED] tool not permitted: {name}"}],
                    "isError": True,
                }
            )
        try:
            res = invoker.invoke(
                name,
                arguments,
                caller="mcp",
                authorization=policy.authorization(),
            )
            return result(
                {
                    "content": [{"type": "text", "text": json.dumps(res.to_dict(), ensure_ascii=False)}],
                    "isError": False,
                }
            )
        except ToolError as exc:
            return result(
                {
                    "content": [{"type": "text", "text": str(exc)}],
                    "isError": True,
                }
            )

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"method not found: {method}"},
    }


def serve_stdio(invoker: ToolInvoker, policy: McpPolicy) -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_request(request, invoker, policy)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps(_error("invalid JSON", -32700), ensure_ascii=False) + "\n")
            sys.stdout.flush()
