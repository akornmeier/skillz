#!/usr/bin/env python3
"""Validate the design-taste package: inventory, links, retired names, notice, provenance, tokens, and evals."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

PACKAGE = Path(__file__).resolve().parents[1]
SKILLS = PACKAGE.parent
REPO = SKILLS.parent
NAME = "design-taste"
RETIRED_NAMES = {
    "animation-vocabulary",
    "apple-design",
    "find-animation-opportunities",
    "improve-animations",
    "prototype",
    "review-animations",
    "emil-design-eng",
    "ui-rules",
    "typography",
}
LEAVES = {
    "references/animation-performance.md",
    "references/animation-plan-template.md",
    "references/animation-vocabulary.md",
    "references/apple-design.md",
    "references/choreography.md",
    "references/design-engineering-catalog.md",
    "references/gestures.md",
    "references/maintenance.md",
    "references/motion-principles.md",
    "references/motion-standards.md",
    "references/print.md",
    "references/provenance.md",
    "references/tokens.md",
    "references/typography.md",
    "templates/typography.css",
    "workflows/apply-motion.md",
    "workflows/find-opportunities.md",
    "workflows/improve-motion.md",
    "workflows/prototype.md",
    "workflows/review-motion.md",
}
PACKAGE_FILES = LEAVES | {"SKILL.md", "NOTICE.md", "evals/evals.json", "scripts/validate.py"}
# Leaves that record the package itself rather than adapt a source.
RECORD_LEAVES = {"references/provenance.md", "references/maintenance.md"}
PROVENANCE_STATUSES = {"kept", "changed", "new", "local", "dropped"}
# Built in two parts so this file does not contain the syntax it rejects.
SKILL_SYNTAX = "/" + "skill:"
EXPECTED_PROFILES = ["fast/economical", "balanced/default", "highest-reasoning"]
REQUIRED_MODES = {
    "build", "check", "mock", "type", "print", "apply", "review",
    "opportunities", "improve", "name", "apple", "prototype", "none",
}
TOKENS = {
    "light": {"bg": "#fafafa", "text": "#222222", "text-muted": "#5c5c5c", "ok": "#1a7f37", "danger": "#cf222e"},
    "dark": {"bg": "#121212", "text": "#e3e3e3", "text-muted": "#9a9a9a", "ok": "#3fb950", "danger": "#ff6b6b"},
}
STYLESHEET_ROLES = ("bg", "text", "text-muted")
EM_DASH = "\u2014"
# The package's own cap on the SKILL.md body, well under the Agent Skills 500-line guidance.
MAX_BODY_LINES = 200


def frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError("missing frontmatter")
    head, body = text[4:].split("\n---\n", 1)
    return head, body


def scalar(fm: str, key: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(key)}:\s*(.+)$", fm)
    return match.group(1).strip().strip("\"'") if match else None


def links(text: str) -> list[str]:
    return re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)


def slug(text: str) -> str:
    value = re.sub(r"<[^>]+>", "", text.strip().lower())
    value = re.sub(r"[^\w\- ]", "", value, flags=re.UNICODE)
    return re.sub(r"[ ]+", "-", value)


def anchors(path: Path) -> set[str]:
    found: set[str] = set()
    counts: dict[str, int] = {}
    for heading in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*$", path.read_text(encoding="utf-8")):
        base = slug(heading)
        number = counts.get(base, 0)
        found.add(base if number == 0 else f"{base}-{number}")
        counts[base] = number + 1
    return found


def luminance(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def css_tokens(css: str) -> dict[str, dict[str, str]]:
    """Read --name: #hex pairs from the light :root block and the dark media block."""
    split = css.find("@media (prefers-color-scheme: dark)")
    if split == -1:
        return {"light": {}, "dark": {}}
    pattern = re.compile(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})\b")
    return {
        "light": {k: v.lower() for k, v in pattern.findall(css[:split])},
        "dark": {k: v.lower() for k, v in pattern.findall(css[split:])},
    }


def main() -> int:
    errors: list[str] = []

    def add(path: Path | str, reason: str) -> None:
        rel = path.relative_to(REPO) if isinstance(path, Path) else path
        errors.append(f"ERROR {rel}: {reason}")

    actual = {str(p.relative_to(PACKAGE)) for p in PACKAGE.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    if actual != PACKAGE_FILES:
        add(PACKAGE, f"inventory mismatch; missing={sorted(PACKAGE_FILES - actual)}, extra={sorted(actual - PACKAGE_FILES)}")

    # Frontmatter and router size.
    root = PACKAGE / "SKILL.md"
    root_text = root.read_text(encoding="utf-8")
    try:
        fm, body = frontmatter(root_text)
        if scalar(fm, "name") != NAME:
            add(root, f"name must be {NAME}")
        description = scalar(fm, "description") or ""
        if not 1 <= len(description) <= 1024:
            add(root, f"description must be 1-1024 characters, found {len(description)}")
        if scalar(fm, "disable-model-invocation") == "true":
            add(root, "must remain automatically discoverable")
        if len(body.strip().splitlines()) > MAX_BODY_LINES:
            add(root, f"body exceeds {MAX_BODY_LINES} lines")
    except ValueError as error:
        add(root, str(error))

    # Every leaf is linked directly from the router, one level deep.
    root_targets = {t.split("#", 1)[0] for t in links(root_text) if t.startswith(("references/", "workflows/", "templates/"))}
    if LEAVES - root_targets:
        add(root, f"does not directly link leaves: {sorted(LEAVES - root_targets)}")
    for target in root_targets:
        if len(Path(target).parts) != 2:
            add(root, f"leaf link deeper than one level: {target}")

    # Links, anchors, contents lists, em dashes, harness-specific syntax.
    for path in sorted(PACKAGE.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".css", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        if EM_DASH in text:
            add(path, f"contains an em dash (U+2014) on line {text[:text.index(EM_DASH)].count(chr(10)) + 1}")
        if SKILL_SYNTAX in text:
            add(path, f"uses harness-specific {SKILL_SYNTAX} syntax")
        if path.suffix != ".md":
            continue
        if path not in {root, PACKAGE / "NOTICE.md"} and len(text.splitlines()) > 100 and not re.search(r"(?mi)^## Contents\s*$", text):
            add(path, "longer than 100 lines without a ## Contents section")
        for link in links(text):
            if "://" in link or link.startswith("mailto:"):
                continue
            file_part, separator, anchor = link.partition("#")
            target = path if not file_part else (path.parent / unquote(file_part)).resolve()
            if not target.is_file():
                add(path, f"broken link -> {link}")
            elif separator and unquote(anchor) not in anchors(target):
                add(path, f"broken anchor -> {link}")

    # Retired names stay retired.
    for name in sorted(RETIRED_NAMES):
        if (SKILLS / name).exists():
            add(SKILLS / name, "retired skill package still exists")
    try:
        lock = json.loads((REPO / ".skill-lock.json").read_text(encoding="utf-8"))
        collisions = sorted(set(lock.get("skills", {})) & (RETIRED_NAMES | {NAME}))
        if collisions:
            add(".skill-lock.json", f"locally maintained names are installer-managed: {collisions}")
    except (OSError, json.JSONDecodeError) as error:
        add(".skill-lock.json", f"unreadable: {error}")

    # License notice.
    notice = PACKAGE / "NOTICE.md"
    notice_text = notice.read_text(encoding="utf-8") if notice.is_file() else ""
    for required in ("Copyright (c) 2026 Emil Kowalski", "Permission is hereby granted", "Kenneth Wang"):
        if required not in notice_text:
            add(notice, f"missing notice text: {required!r}")

    # Provenance: one row per adapted leaf, with a known status.
    provenance = PACKAGE / "references/provenance.md"
    prov_text = provenance.read_text(encoding="utf-8") if provenance.is_file() else ""
    rows = dict(re.findall(r"(?m)^\| `([^`]+)` \|[^|]*\| (\w+) \|", prov_text))
    for leaf in sorted(LEAVES - RECORD_LEAVES):
        if leaf not in rows:
            add(provenance, f"no provenance row for {leaf}")
        elif rows[leaf] not in PROVENANCE_STATUSES:
            add(provenance, f"unknown status {rows[leaf]!r} for {leaf}")

    # Tokens: exact values, stylesheet agreement, and contrast.
    tokens_path = PACKAGE / "references/tokens.md"
    tokens_text = tokens_path.read_text(encoding="utf-8") if tokens_path.is_file() else ""
    found = css_tokens(tokens_text)
    if "--accent:" in tokens_text:
        add(tokens_path, "declares an accent; each piece picks its own")
    stylesheet = PACKAGE / "templates/typography.css"
    sheet = css_tokens(stylesheet.read_text(encoding="utf-8").replace("@media screen and (prefers-color-scheme: dark)", "@media (prefers-color-scheme: dark)")) if stylesheet.is_file() else {"light": {}, "dark": {}}
    report: list[str] = []
    for mode, expected in TOKENS.items():
        for role, value in expected.items():
            if found[mode].get(role) != value:
                add(tokens_path, f"{mode} --{role} must be {value}, found {found[mode].get(role)}")
            if role in STYLESHEET_ROLES and sheet[mode].get(role) != value:
                add(stylesheet, f"{mode} --{role} must match tokens.md ({value}), found {sheet[mode].get(role)}")
        bg = found[mode].get("bg")
        for role in ("text", "text-muted", "ok", "danger"):
            fg = found[mode].get(role)
            if not (bg and fg):
                continue
            ratio = contrast(fg, bg)
            report.append(f"{mode} {role} {fg} on {bg} {ratio:.2f}")
            if ratio < 4.5:
                add(tokens_path, f"{mode} {role} {fg} on {bg} is {ratio:.2f}:1, below 4.5:1")

    # Evals.
    evals = PACKAGE / "evals/evals.json"
    cases: list[dict] = []
    try:
        definitions = json.loads(evals.read_text(encoding="utf-8"))
        if definitions.get("schema") != 1 or definitions.get("skill") != NAME:
            add(evals, f"schema must be 1 and skill must be {NAME}")
        if definitions.get("requiredProfiles") != EXPECTED_PROFILES:
            add(evals, f"requiredProfiles must be {EXPECTED_PROFILES}")
        cases = definitions.get("cases", [])
        ids = [case.get("id") for case in cases]
        if len(ids) != len(set(ids)) or not all(isinstance(i, str) and i.startswith(f"{NAME}-") for i in ids):
            add(evals, f"case IDs must be unique and start with {NAME}-")
        missing_modes = REQUIRED_MODES - {case.get("mode") for case in cases}
        if missing_modes:
            add(evals, f"modes without a case: {sorted(missing_modes)}")
        for case in cases:
            for field in ("expectedBehavior", "forbiddenBehavior"):
                items = case.get(field)
                if not isinstance(items, list) or len(items) < 2 or not all(isinstance(i, str) and i.strip() for i in items):
                    add(evals, f"{case.get('id')}: needs at least two {field} entries")
            if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                add(evals, f"{case.get('id')}: prompt missing")
    except (OSError, json.JSONDecodeError) as error:
        add(evals, f"unreadable: {error}")

    for line in report:
        print(line)
    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"{NAME} validation passed: {len(LEAVES)} leaves, {len(RETIRED_NAMES)} retired names absent, {len(cases)} eval cases.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
