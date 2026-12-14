#!/usr/bin/env python3
"""The smallest honest MCP server: our design tokens as three tools.

MCP (Model Context Protocol) is JSON-RPC messages, one per line, over stdin/stdout
(or HTTP for remote servers such as Penpot). The client (Claude Code) asks
"tools/list", shows the model the names and descriptions, and when the model
decides to use one, sends "tools/call". That is all an MCP server is.

Connect it (from this folder):
    claude mcp add tokens -- python3 "$PWD/tokens_mcp.py"
Then in Claude Code: /mcp shows "tokens" with its three tools.
Standard library only; no SDK on purpose, so every message is visible below.
"""

import json
import sys
from pathlib import Path

import build_tokens

HERE = Path(__file__).resolve().parent
SRC = HERE / "tokens" / "tokens.json"

TOOLS = [
    {
        "name": "list_tokens",
        "description": "List design tokens with their final values. Optional prefix, e.g. 'color.'",
        "inputSchema": {"type": "object", "properties": {"prefix": {"type": "string"}}},
    },
    {
        "name": "set_token",
        "description": "Change one existing token's value in tokens.json (a value or an alias like "
                       "'{color.green.700}') and rebuild dist/tokens.css and dist/tokens.js.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "value": {"type": "string"}},
            "required": ["name", "value"],
        },
    },
    {
        "name": "build",
        "description": "Rebuild dist/tokens.css and dist/tokens.js from tokens.json.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def load():
    return json.loads(SRC.read_text(encoding="utf-8"))


def values():
    return build_tokens.resolve(build_tokens.merge_sets(load()))


def set_token(name, value):
    doc = load()
    order = doc.get("$metadata", {}).get("tokenSetOrder") or [None]
    for set_name in reversed(order):  # the last set that defines it wins, so edit that one
        node = doc[set_name] if set_name else doc
        for part in name.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if isinstance(node, dict) and "$value" in node:
            node["$value"] = value
            SRC.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            build_tokens.main(["build_tokens.py"])
            return f"{name} = {value} (set '{set_name}'); rebuilt dist/"
    raise KeyError(f"no token named {name}")


def call(name, args):
    if name == "list_tokens":
        prefix = args.get("prefix", "")
        return "\n".join(f"{k} = {v}" for k, v in values().items() if k.startswith(prefix))
    if name == "set_token":
        return set_token(args["name"], args["value"])
    if name == "build":
        build_tokens.main(["build_tokens.py"])
        return "rebuilt dist/"
    raise KeyError(f"unknown tool {name}")


def handle(msg):
    method, params = msg.get("method"), msg.get("params") or {}
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "lmi-tokens", "version": "1.0"},
        }
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        try:
            text, error = call(params["name"], params.get("arguments") or {}), False
        except Exception as exc:  # report to the model instead of crashing the server
            text, error = f"error: {exc}", True
        return {"content": [{"type": "text", "text": text}], "isError": error}
    if method == "ping":
        return {}
    raise LookupError(method)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        if "id" not in msg:  # a notification, e.g. notifications/initialized: no reply
            continue
        try:
            reply = {"jsonrpc": "2.0", "id": msg["id"], "result": handle(msg)}
        except LookupError as exc:
            reply = {"jsonrpc": "2.0", "id": msg["id"],
                     "error": {"code": -32601, "message": f"method not found: {exc}"}}
        sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    # build_tokens.main prints a status line; keep stdout clean for JSON-RPC
    _print = print
    build_tokens.print = lambda *a, **k: _print(*a, file=sys.stderr, **k)
    main()
