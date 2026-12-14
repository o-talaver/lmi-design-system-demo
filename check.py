#!/usr/bin/env python3
"""Guardrails for people and agents.

    python3 check.py      # exit 0 = clean, 1 = something to fix

1. No raw colours outside tokens.json. An agent asked to "make the button orange"
   will happily write #ff8800 into a component; this catches it.
2. Text/background token pairs meet WCAG AA contrast (4.5:1), read from the built
   dist/tokens.css. A new brand colour that makes white text unreadable fails here.
The agent's instructions (AGENTS.md) tell it to run this after every change.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(")
CHECKED = ["ui/*.js", "*.html"]
AA = 4.5
# (text, background) pairs that the components actually use
PAIRS = [
    ("on-brand", "brand"),       # primary button, header
    ("on-brand", "danger"),      # danger button
    ("brand", "surface"),        # secondary button
    ("brand", "brand-soft"),     # badge
    ("accent", "accent-soft"),   # accent badge
    ("text", "background"),
    ("text", "surface"),
    ("text-muted", "surface"),   # card meta line
]


def offences(root=HERE):
    found = []
    for pattern in CHECKED:
        for path in sorted(root.glob(pattern)):
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if RAW_COLOUR.search(line):
                    found.append(f"{path.relative_to(root)}:{no}: {line.strip()}")
    return found


def luminance(hex_colour):
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def contrast_problems(css_text):
    colours = dict(re.findall(r"--color-([\w-]+):\s*(#[0-9a-fA-F]{3,6});", css_text))
    problems = []
    # plus every "on-X" text colour against its X, so a new role (on-cta/cta) is checked too
    auto = [(name, name[3:]) for name in colours if name.startswith("on-")]
    for fg, bg in dict.fromkeys(PAIRS + auto):
        if fg in colours and bg in colours:
            ratio = contrast(colours[fg], colours[bg])
            if ratio < AA:
                problems.append(f"contrast {fg} on {bg}: {ratio:.2f}:1 < {AA}:1 (WCAG AA)")
    return problems


def report(root=HERE):
    lines = offences(root)
    css = root / "dist" / "tokens.css"
    if css.exists():
        lines += contrast_problems(css.read_text(encoding="utf-8"))
    else:
        lines.append("dist/tokens.css missing: run python3 build_tokens.py first")
    return lines


if __name__ == "__main__":
    bad = report()
    for line in bad:
        print(line)
    print("OK: tokens only, contrast AA" if not bad else f"{len(bad)} problem(s): fix before saying done")
    sys.exit(1 if bad else 0)
