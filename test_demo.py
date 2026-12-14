#!/usr/bin/env python3
"""Tests for the demo's TOOLS (build, check, MCP server):  python3 test_demo.py

They run on their own small token file, never on tokens/tokens.json, so any
design change (new palette, renamed scale, new component) leaves them green.
Whether the current design is acceptable is check.py's job, not these tests'.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import build_tokens
import check

HERE = Path(__file__).resolve().parent

FIXTURE = {
    "core": {
        "color": {
            "base": {"$type": "color", "$value": "#245b4c"},
            "white": {"$type": "color", "$value": "#ffffff"},
            "ink": {"$type": "color", "$value": "#1d1c1a"},
        },
        "radius": {"sm": {"$type": "dimension", "$value": "6px"}},
    },
    "semantic": {
        "color": {
            "brand": {"$type": "color", "$value": "{color.base}"},
            "on-brand": {"$type": "color", "$value": "{color.white}"},
            "surface": {"$type": "color", "$value": "{color.white}"},
            "text": {"$type": "color", "$value": "{color.ink}"},
        },
    },
    "$themes": [],
    "$metadata": {"tokenSetOrder": ["core", "semantic"]},
}


def write_fixture(path, doc=FIXTURE):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_fixture(tmp, doc=FIXTURE):
    src = tmp / "tokens.json"
    write_fixture(src, doc)
    build_tokens.main(["build_tokens.py", str(src), str(tmp / "dist")])
    return (tmp / "dist" / "tokens.css").read_text(encoding="utf-8"), \
        (tmp / "dist" / "tokens.js").read_text(encoding="utf-8")


class BuildTokens(unittest.TestCase):
    def test_alias_and_set_order(self):
        values = build_tokens.resolve(build_tokens.merge_sets(FIXTURE))
        self.assertEqual(values["color.brand"], "#245b4c")

    def test_later_set_overrides(self):
        doc = {
            "light": {"bg": {"$value": "white"}},
            "dark": {"bg": {"$value": "black"}},
            "$metadata": {"tokenSetOrder": ["light", "dark"]},
        }
        self.assertEqual(build_tokens.resolve(build_tokens.merge_sets(doc))["bg"], "black")

    def test_single_tree_without_sets(self):
        doc = {"space": {"1": {"$value": "4px"}}}
        self.assertEqual(build_tokens.resolve(build_tokens.merge_sets(doc)), {"space.1": "4px"})

    def test_unknown_alias_fails(self):
        with self.assertRaises(KeyError):
            build_tokens.resolve({"a": {"$value": "{nope}"}})

    def test_alias_loop_fails(self):
        with self.assertRaises(ValueError):
            build_tokens.resolve({"a": {"$value": "{b}"}, "b": {"$value": "{a}"}})

    def test_shipped_tokens_build(self):
        doc = json.loads((HERE / "tokens" / "tokens.json").read_text(encoding="utf-8"))
        self.assertIn("color.brand", build_tokens.resolve(build_tokens.merge_sets(doc)))


class EndToEnd(unittest.TestCase):
    """The lecture idea: change one base value, rebuild, every output follows."""

    def test_change_one_base_value_reaches_css_and_js(self):
        with tempfile.TemporaryDirectory() as tmp:
            doc = json.loads(json.dumps(FIXTURE))
            doc["core"]["color"]["base"]["$value"] = "#6b21a8"
            css, js = build_fixture(Path(tmp), doc)
            self.assertIn("--color-brand: #6b21a8;", css)
            self.assertIn('"color.brand": "#6b21a8"', js)


class Check(unittest.TestCase):
    def test_catches_raw_hex(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "ui").mkdir()
            (tmp / "ui" / "x.js").write_text("a { color: var(--color-brand); }\n", encoding="utf-8")
            self.assertEqual(check.offences(tmp), [])
            (tmp / "ui" / "x.js").write_text("a { background: #ff8800; }\n", encoding="utf-8")
            self.assertEqual(len(check.offences(tmp)), 1)

    def test_known_ratios(self):
        self.assertAlmostEqual(check.contrast("#ffffff", "#000000"), 21.0, places=1)
        self.assertAlmostEqual(check.contrast("#ffffff", "#245b4c"), 7.85, places=2)

    def test_pale_brand_fails_contrast(self):
        with tempfile.TemporaryDirectory() as tmp:
            css, _ = build_fixture(Path(tmp))
            self.assertEqual(check.contrast_problems(css), [])
            doc = json.loads(json.dumps(FIXTURE))
            doc["core"]["color"]["base"]["$value"] = "#9ad1b9"  # pale mint: white text unreadable
            css, _ = build_fixture(Path(tmp), doc)
            problems = check.contrast_problems(css)
            self.assertTrue(any("on-brand on brand" in p for p in problems), problems)

    def test_any_on_x_pair_is_checked(self):
        css = ":root {\n  --color-cta: #fde68a;\n  --color-on-cta: #ffffff;\n}\n"
        self.assertTrue(any("on-cta on cta" in p for p in check.contrast_problems(css)))


class McpServer(unittest.TestCase):
    """Talk to tokens_mcp.py exactly as Claude Code does: JSON lines over stdio."""

    def test_initialize_list_call_and_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            demo = Path(tmp) / "demo"
            demo.mkdir()
            for name in ("tokens_mcp.py", "build_tokens.py"):
                shutil.copy(HERE / name, demo / name)
            write_fixture(demo / "tokens" / "tokens.json")
            before = (demo / "tokens" / "tokens.json").read_text(encoding="utf-8").splitlines()
            msgs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                 "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "test", "version": "0"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "set_token", "arguments": {"name": "color.base", "value": "#6b21a8"}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                 "params": {"name": "list_tokens", "arguments": {"prefix": "color.brand"}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                 "params": {"name": "set_token", "arguments": {"name": "color.nope", "value": "x"}}},
            ]
            stdin = "".join(json.dumps(m) + "\n" for m in msgs)
            out = subprocess.run([sys.executable, str(demo / "tokens_mcp.py")], input=stdin,
                                 capture_output=True, text=True, timeout=30, check=True).stdout
            replies = {r["id"]: r for r in map(json.loads, out.splitlines())}
            self.assertEqual(sorted(replies), [1, 2, 3, 4, 5])  # no reply to the notification
            self.assertEqual([t["name"] for t in replies[2]["result"]["tools"]],
                             ["list_tokens", "set_token", "build"])
            self.assertFalse(replies[3]["result"]["isError"])
            self.assertIn("color.brand = #6b21a8", replies[4]["result"]["content"][0]["text"])
            self.assertTrue(replies[5]["result"]["isError"])
            css = (demo / "dist" / "tokens.css").read_text(encoding="utf-8")
            self.assertIn("--color-brand: #6b21a8;", css)
            # set_token keeps the file format: git diff shows exactly one changed line
            after = (demo / "tokens" / "tokens.json").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(before), len(after))
            changed = [(a, b) for a, b in zip(before, after) if a != b]
            self.assertEqual(len(changed), 1, changed)
            self.assertIn("#6b21a8", changed[0][1])

    def test_shipped_tokens_json_is_in_mcp_format(self):
        """tokens.json as committed is byte-equal to what set_token would write."""
        text = (HERE / "tokens" / "tokens.json").read_text(encoding="utf-8")
        self.assertEqual(text, json.dumps(json.loads(text), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
