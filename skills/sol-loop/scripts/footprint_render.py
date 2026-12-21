#!/usr/bin/env python3
"""Markdown <details> and on-demand T3 HTML Drift Card renderers for sol-loop footprint.py.

Pure presentation helpers with zero imports back to footprint.py. Standard library only; Python 3.9+.
"""

from __future__ import annotations

import html
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "drift-card.html"


def format_footprint_line(
    added: int, deleted: int, net: int, files_changed: int, new_files_count: int,
    new_deps: list[dict], tripwires: list[dict],
) -> str:
    net_s = f"+{net}" if net > 0 else str(net)
    fword = "file" if files_changed == 1 else "files"
    dep_s = "0 new deps" if not new_deps else f"+{len(new_deps)} {'dep' if len(new_deps) == 1 else 'deps'} ({', '.join(d['name'] for d in new_deps)})"
    trip_s = ", ".join(t["label"] for t in tripwires) if tripwires else "none"
    return f"Footprint: +{added}/-{deleted} (net {net_s}), {files_changed} {fword} ({new_files_count} new), {dep_s}; tripwires: {trip_s}"


def parse_reviewers(raw_items: list[str] | None) -> list[dict]:
    return [
        {"model": p[0], "verdict": p[1] if len(p) >= 2 else "REVIEWED", "drift": p[2] if len(p) == 3 else "ok"}
        for raw in (raw_items or []) for p in [[x.strip() for x in raw.split("|", 2)]]
    ]


def overall_status(result: dict, reviewers: list[dict]) -> str:
    if any(r["drift"].lower().startswith("warn") for r in reviewers) or any(t.get("pause") for t in result.get("tripwires", [])) or (result.get("course") or {}).get("protected_hits"):
        return "warn"
    return "caution" if (result.get("tripwires") or (result.get("plan_drift") or {}).get("unplanned_files") or result.get("high_risk_size")) else "ok"


def _code(val: object) -> str:
    return "`" + str(val).replace("\r", "\\r").replace("\n", "\\n").replace("`", "'") + "`"


def _split_text(result: dict) -> str:
    flags = [lbl for lbl, on in (("high-risk >800", result.get("high_risk_size")), ("test/docs only", result.get("test_or_docs_only"))) if on]
    return f"behavior {result['behavior_lines']} / test {result.get('test_lines', 0)} / doc {result.get('doc_lines', 0)}" + (f" ({', '.join(flags)})" if flags else "")


def render_markdown(result: dict, reviewers: list[dict] | None = None, fixes: str | None = None) -> str:
    """Return empty string on clean diffs; emit compact <details> only on warnings, waivers, unplanned files, or protected hits."""
    revs, trips, waivers = reviewers or [], result.get("tripwires") or [], result.get("waivers") or []
    course = result.get("course") or {}
    protected = course.get("protected_hits") or []
    unplanned = (result.get("plan_drift") or {}).get("unplanned_files") or []
    if not (trips or waivers or protected or unplanned or result.get("high_risk_size") or any(r["drift"].lower().startswith("warn") for r in revs)):
        return ""

    status, areas = overall_status(result, revs), result.get("areas") or []
    esc = lambda s: html.escape(str(s), quote=False)
    aword, tword = ("area" if len(areas) == 1 else "areas"), ("tripwire" if len(trips) == 1 else "tripwires")
    lines = ["<details>", f"<summary>Drift &amp; Tripwires: {status} · {len(areas)} {aword} · {len(trips)} {tword}</summary>", ""]
    if protected:
        lines.append("- **Protected hits:** " + ", ".join(_code(h) for h in protected))
    if trips:
        lines.append("- **Tripwires:** " + ", ".join(_code(t["label"]) + (" (pause)" if t.get("pause") else "") for t in trips))
    if waivers:
        lines.append("- **Pre-authorized waivers:** " + ", ".join(_code(f"{w['kind']}({w['target']})") for w in waivers))
    if unplanned:
        lines.append(f"- **Unplanned files vs {_code(result['plan_drift']['plan'])}:** " + ", ".join(_code(u) for u in unplanned))
    if areas:
        text = ", ".join(f"{_code(a['area'])} (+{a['added']}/-{a['deleted']})" for a in areas)
        if result.get("course") is not None:
            unmapped = course.get("unmapped_files") or []
            text += "; unmapped: " + (", ".join(_code(u) for u in unmapped) if unmapped else "none")
        lines.append(f"- **Areas touched:** {text}")
    if "behavior_lines" in result:
        lines.append(f"- **Diff split:** {_split_text(result)}")
    if revs:
        rev_s = "- **Reviewers:** " + "; ".join(f"{_code(r['model'])} ({esc(r['verdict'])}): {esc(r['drift'])}" for r in revs)
        lines.append(f"{rev_s}; {esc(fixes)}" if fixes else rev_s)
    elif fixes:
        lines.append(f"- **Review fixes:** {esc(fixes)}")
    lines.append("</details>")
    return "\n".join(lines)


def render_t3_html(result: dict, reviewers: list[dict] | None = None, fixes: str | None = None, template_path: Path = TEMPLATE) -> str:
    if not template_path.is_file():
        raise FileNotFoundError(f"drift-card template missing: {template_path}")
    esc = lambda s: html.escape(str(s), quote=True)
    revs, areas, trips, waivers = reviewers or [], result.get("areas") or [], result.get("tripwires") or [], result.get("waivers") or []
    course, plan_drift = result.get("course"), result.get("plan_drift")
    status = overall_status(result, revs)
    pill = {"ok": "DRIFT OK", "caution": "CAUTION", "warn": "DRIFT WARN"}[status]
    net_s = f"+{result['net']}" if result["net"] > 0 else str(result["net"])
    dev_n = len(result.get("new_dev_deps") or [])
    dep_sub = f"new deps (+{dev_n} dev)" if dev_n else "new runtime deps"

    metrics = (
        f'<div class="box"><div class="head"><span class="pill pill-{status}">{pill}</span>'
        f'<span class="mono">base {esc(result["base"][:7])}</span></div><div class="metrics">'
        f'<div class="m"><b>+{result["added"]}/-{result["deleted"]}</b><span>net {esc(net_s)} lines</span></div>'
        f'<div class="m"><b>{result["files_changed"]}</b><span>files ({len(result["new_files"])} new)</span></div>'
        f'<div class="m"><b>{len(result["new_deps"])}</b><span>{esc(dep_sub)}</span></div>'
        f'<div class="m"><b>{len(trips)}</b><span>tripwires</span></div></div></div>'
    )
    kv = []
    if course is not None:
        kv.append(f"<dt>Protected</dt><dd>{esc(', '.join(course.get('protected_hits') or [])) or '0 boundary hits'}</dd>")
    if plan_drift is not None:
        unp = plan_drift.get("unplanned_files") or []
        kv.append(f"<dt>Plan drift</dt><dd>{'Unplanned: ' + esc(', '.join(unp)) if unp else 'All touched files declared in ' + esc(plan_drift['plan'])}</dd>")
    if "behavior_lines" in result:
        kv.append(f"<dt>Diff split</dt><dd>{esc(_split_text(result))}</dd>")
    if waivers:
        kv.append("<dt>Waivers</dt><dd>" + esc(", ".join(f"{w['kind']}({w['target']})" for w in waivers)) + "</dd>")
    align = f'<div class="box"><div class="sec-title">Scope &amp; Alignment</div><dl class="kv">{"".join(kv) or "<dt>Status</dt><dd>Clean</dd>"}</dl></div>'

    max_c = max(((a["added"] + a["deleted"]) for a in areas), default=1) or 1
    area_rows = [
        f'<div class="area-row"><span class="area-name" title="{esc(a["area"])}">{esc(a["area"])}</span>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{max(4, round(100 * (a["added"] + a["deleted"]) / max_c)) if (a["added"] + a["deleted"]) else 4}%"></div></div>'
        f'<span class="mono">+{a["added"]}/-{a["deleted"]} ({a["files"]} {"file" if a["files"] == 1 else "files"})</span></div>' for a in areas
    ] or [f'<span class="muted">{"No mapped areas touched." if result["files_changed"] > 0 else "No files changed."}</span>']
    unm = "".join(f'<span class="chip">{esc(u)}</span>' for u in (course or {}).get("unmapped_files") or [])
    unm_html = f'<div class="chips"><span class="muted">Unmapped:</span>{unm}</div>' if unm else ""
    areas_box = f'<div class="box"><div class="sec-title">{"Course Area Impact" if course is not None else "Directory Impact"}</div><div class="areas">{"".join(area_rows)}</div>{unm_html}</div>'

    chips = [f'<span class="chip {"chip-warn" if t.get("pause") else "chip-caution"}">{esc(t["label"])}</span>' for t in trips] + [
        f'<span class="chip">{esc(s["marker"])}({esc(s["file"])}:{s["line"]})</span>' for s in (result.get("shortcuts") or []) if s.get("has_trigger")
    ]
    trips_body = '<div class="chips">' + "".join(chips) + "</div>" if chips else '<span class="muted">No tripwires or shortcut markers triggered.</span>'
    trips_box = f'<div class="box"><div class="sec-title">Tripwires &amp; Shortcuts</div>{trips_body}</div>'
    rev_rows = [
        f'<div class="rev"><span class="rev-model">{esc(r["model"])}</span>'
        f'<span class="pill {"pill-warn" if r["drift"].lower().startswith("warn") else ("pill-caution" if r["verdict"].upper() == "CHANGES" else "pill-ok")}">{esc(r["verdict"])}</span>'
        f'<span class="rev-note">{esc(r["drift"])}</span></div>' for r in revs
    ] + ([f'<div class="rev"><span class="muted">Fixes: {esc(fixes)}</span></div>'] if fixes else [])
    revs_body = '<div class="revs">' + "".join(rev_rows) + "</div>" if rev_rows else '<span class="muted">No reviewer verdicts supplied.</span>'
    revs_box = f'<div class="box"><div class="sec-title">Independent Reviewers</div>{revs_body}</div>'
    return template_path.read_text(encoding="utf-8").replace("{{title}}", f"Architecture & Course Drift ({pill})").replace("{{body}}", "\n".join([metrics, align, areas_box, trips_box, revs_box]))


def render_review_bundle(
    result: dict, diff_chunks: list[tuple[str, str]], untracked_inline: list[tuple[str, str]],
    untracked_names: list[str], omitted_paths: list[str], max_bytes: int, context_text: str | None = None,
    delta_from: str | None = None, delta_lines: int | None = None, delta_new_files: int | None = None,
) -> str:
    """Render a self-contained single-shot review brief for sol-loop Round 1 or Round 2."""
    lines = ["# Review Bundle", ""] + ([context_text.strip(), ""] if context_text else [])
    if result.get("plain_doc_only"):
        lines += ["Eligibility: plain-doc only — `Review: none` eligible (no behavior diff).", ""]
    lines += [result["line"], f"Base: `{result['base']}` · Split: {_split_text(result)}"]
    if delta_from:
        lines.append(f"Delta since `{delta_from}`: {delta_lines} changed line(s), {delta_new_files} new file(s)")
    if (course := result.get("course")):
        invs = [f"{a}: {inv}" for a, inv in (course.get("area_invariants") or []) if inv]
        cparts = [x for x in (
            f"North Star: {course['north_star']}" if course.get("north_star") else "",
            "Non-Goals: " + "; ".join(course["non_goals"]) if course.get("non_goals") else "",
            "Invariants: " + "; ".join(invs) if invs else "",
            "Protected hits: " + ", ".join(course["protected_hits"]) if course.get("protected_hits") else "",
        ) if x]
        if cparts:
            lines += ["", "## Course", *cparts]
    if omitted_paths:
        lines += ["", f"TRUNCATED (limit {max_bytes} bytes). Omitted paths (reviewer MUST inspect from repo before APPROVE): " + ", ".join(omitted_paths)]
    if diff_chunks:
        lines += ["", "## Diff", "```diff", *(chunk.rstrip("\n") for _, chunk in diff_chunks), "```"]
    if untracked_inline:
        lines += ["", "## Declared Untracked Files", *(x for rel, body in untracked_inline for x in (f"### {rel}", "```", body.rstrip("\n"), "```"))]
    if untracked_names:
        lines += ["", "Untracked (names only, not inlined): " + ", ".join(untracked_names)]
    return "\n".join(lines) + "\n"
