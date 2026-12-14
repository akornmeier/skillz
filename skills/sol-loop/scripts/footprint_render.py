#!/usr/bin/env python3
"""Markdown <details> and T3 Code HTML Drift Card renderers for sol-loop footprint.py.

Pure presentation helpers with zero imports back to footprint.py. Standard library only; Python 3.9+.
"""

from __future__ import annotations

import html
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "drift-card.html"


def format_footprint_line(
    added: int,
    deleted: int,
    net: int,
    files_changed: int,
    new_files_count: int,
    new_deps: list[dict],
    tripwires: list[dict],
) -> str:
    net_str = f"+{net}" if net > 0 else str(net)
    file_word = "file" if files_changed == 1 else "files"
    if not new_deps:
        dep_str = "0 new deps"
    else:
        dep_word = "dep" if len(new_deps) == 1 else "deps"
        dep_names = ", ".join(d["name"] for d in new_deps)
        dep_str = f"+{len(new_deps)} {dep_word} ({dep_names})"
    trip_str = ", ".join(t["label"] for t in tripwires) if tripwires else "none"
    return (
        f"Footprint: +{added}/-{deleted} (net {net_str}), "
        f"{files_changed} {file_word} ({new_files_count} new), {dep_str}; tripwires: {trip_str}"
    )


def parse_reviewers(raw_items: list[str] | None) -> list[dict]:
    parsed: list[dict] = []
    for raw in raw_items or []:
        parts = [p.strip() for p in raw.split("|", 2)]
        if len(parts) == 1:
            parsed.append({"model": parts[0], "verdict": "REVIEWED", "drift": "ok"})
        elif len(parts) == 2:
            parsed.append({"model": parts[0], "verdict": parts[1], "drift": "ok"})
        else:
            parsed.append({"model": parts[0], "verdict": parts[1], "drift": parts[2]})
    return parsed


def overall_status(result: dict, reviewers: list[dict]) -> str:
    has_drift_warn = any(r["drift"].lower().startswith("warn") for r in reviewers)
    has_pause = any(t.get("pause") for t in result.get("tripwires", []))
    course = result.get("course") or {}
    unapproved_protected = (
        course["unapproved_protected_hits"]
        if "unapproved_protected_hits" in course
        else (course.get("protected_hits") or [])
    )
    has_protected = bool(unapproved_protected)
    if has_drift_warn or has_pause or has_protected:
        return "warn"
    has_unplanned = bool((result.get("plan_drift") or {}).get("unplanned_files"))
    if result.get("tripwires") or has_unplanned:
        return "caution"
    return "ok"


def render_markdown(
    result: dict,
    reviewers: list[dict] | None = None,
    course_fit: str | None = None,
    fixes: str | None = None,
) -> str:
    revs = reviewers or []
    status = overall_status(result, revs)
    areas = result.get("areas") or []
    trips = result.get("tripwires") or []
    course = result.get("course")
    plan_drift = result.get("plan_drift")

    area_word = "area" if len(areas) == 1 else "areas"
    trip_word = "tripwire" if len(trips) == 1 else "tripwires"
    summary = f"Architecture &amp; Course Drift: {status} · {len(areas)} {area_word} · {len(trips)} {trip_word}"

    md_esc = lambda s: html.escape(str(s), quote=False)

    def code_span(s: object) -> str:
        t = str(s).replace("\r", "\\r").replace("\n", "\\n").replace("`", "'")
        return f"`{t}`"

    fit_text = course_fit or (plan_drift.get("course_fit") if plan_drift else None)
    if not fit_text:
        if course and course.get("north_star"):
            fit_text = f"North Star: {course['north_star']}"
        else:
            fit_text = "no specs/COURSE.md in repo"
    fit_text = md_esc(fit_text)
    if course:
        hits = course.get("protected_hits") or []
        approved = set(course.get("approved_protected_hits") or [])
        if hits:
            labels = [f"{code_span(h)} (approved)" if h in approved else code_span(h) for h in hits]
            prot_note = f"Protected Boundary hits: {', '.join(labels)}"
        else:
            prot_note = "0 Protected Boundary hits"
        fit_line = f"- **Course fit:** {fit_text} ({prot_note})"
    else:
        fit_line = f"- **Course fit:** {fit_text}"

    if areas:
        area_parts = [f"{code_span(a['area'])} (+{a['added']}/-{a['deleted']})" for a in areas]
        areas_text = ", ".join(area_parts)
    else:
        areas_text = "none"
    if course is not None:
        unmapped = course.get("unmapped_files") or []
        areas_text += f"; unmapped: {', '.join(code_span(u) for u in unmapped) if unmapped else 'none'}"
    area_line = f"- **Areas touched:** {areas_text}"

    lines = ["<details>", f"<summary>{summary}</summary>", "", fit_line, area_line]
    if plan_drift is not None:
        unplanned = plan_drift.get("unplanned_files") or []
        if unplanned:
            plan_text = f"unplanned files vs {code_span(plan_drift['plan'])}: {', '.join(code_span(u) for u in unplanned)}"
        else:
            plan_text = f"all touched files declared in {code_span(plan_drift['plan'])}"
        lines.append(f"- **Plan vs. actual:** {plan_text}")

    dep_count = len(result.get("new_deps") or [])
    dev_dep_count = len(result.get("new_dev_deps") or [])
    over_count = len(result.get("oversized_files") or [])
    sc_count = len(result.get("shortcuts") or [])
    no_trig = sum(1 for s in (result.get("shortcuts") or []) if not s.get("has_trigger"))
    dep_part = f"{dep_count} new deps" + (f" (+{dev_dep_count} dev)" if dev_dep_count else "")
    sc_note = f"{sc_count} `simplicity:`/`ponytail:` markers" + (f" ({no_trig} missing trigger)" if no_trig else "")
    lines.append(f"- **Structure & shortcuts:** {dep_part}, {over_count} files >1k lines, {sc_note}")

    if "prod_lines" in result:
        tag = " (test/docs only)" if result.get("test_or_docs_only") else ""
        lines.append(f"- **Diff split:** prod {result['prod_lines']} / test {result.get('test_lines', 0)} / doc {result.get('doc_lines', 0)}{tag}")

    history = result.get("history")
    if isinstance(history, dict) and history.get("commits"):
        commits = history["commits"]
        h_parts = [f"{code_span(c['sha'])} (prod {c['prod_lines']}/test {c['test_lines']}/doc {c['doc_lines']})" for c in commits]
        lines.append(f"- **Recent history:** zero-prod streak {history.get('zero_prod_streak', 0)}; {', '.join(h_parts)}")

    if revs:
        rev_parts = [f"{code_span(r['model'])} ({md_esc(r['verdict'])}): {md_esc(r['drift'])}" for r in revs]
        rev_line = "- **Reviewers:** " + "; ".join(rev_parts)
        if fixes:
            rev_line += f"; {md_esc(fixes)}"
        lines.append(rev_line)
    elif fixes:
        lines.append(f"- **Review fixes:** {md_esc(fixes)}")

    lines.append("</details>")
    return "\n".join(lines)


def render_t3_html(
    result: dict,
    reviewers: list[dict] | None = None,
    course_fit: str | None = None,
    fixes: str | None = None,
    template_path: Path = TEMPLATE,
) -> str:
    if not template_path.is_file():
        raise FileNotFoundError(f"drift-card template missing: {template_path}")
    esc = lambda s: html.escape(str(s), quote=True)
    revs = reviewers or []
    status = overall_status(result, revs)
    pill_label = {"ok": "DRIFT OK", "caution": "CAUTION", "warn": "DRIFT WARN"}[status]
    net = result["net"]
    net_str = f"+{net}" if net > 0 else str(net)
    areas = result.get("areas") or []
    course = result.get("course")
    plan_drift = result.get("plan_drift")
    trips = result.get("tripwires") or []
    shortcuts = result.get("shortcuts") or []

    # 1. Summary & Metrics box
    dev_deps = result.get("new_dev_deps") or []
    dep_sub = f"new deps (+{len(dev_deps)} dev)" if dev_deps else "new runtime deps"
    metrics_html = (
        f'<div class="box"><div class="head">'
        f'<span class="pill pill-{status}">{pill_label}</span>'
        f'<span class="mono">base {esc(result["base"][:7])}</span></div>'
        f'<div class="metrics">'
        f'<div class="m"><b>+{result["added"]}/-{result["deleted"]}</b><span>net {esc(net_str)} lines</span></div>'
        f'<div class="m"><b>{result["files_changed"]}</b><span>files ({len(result["new_files"])} new)</span></div>'
        f'<div class="m"><b>{len(result["new_deps"])}</b><span>{esc(dep_sub)}</span></div>'
        f'<div class="m"><b>{len(trips)}</b><span>tripwires</span></div>'
        f'</div></div>'
    )

    # 2. Course & Plan alignment box
    fit_text = course_fit or (plan_drift.get("course_fit") if plan_drift else None)
    if not fit_text:
        fit_text = (course or {}).get("north_star") or "No specs/COURSE.md in repository"
    kv_rows = [f"<dt>Course fit</dt><dd>{esc(fit_text)}</dd>"]
    if course is not None:
        hits = course.get("protected_hits") or []
        approved = set(course.get("approved_protected_hits") or [])
        if hits:
            labels = [f"{h} (approved)" if h in approved else h for h in hits]
            prot_html = esc(", ".join(labels))
        else:
            prot_html = "0 boundary hits"
        kv_rows.append(f"<dt>Protected</dt><dd>{prot_html}</dd>")
    if plan_drift is not None:
        unplanned = plan_drift.get("unplanned_files") or []
        if unplanned:
            kv_rows.append(f"<dt>Plan drift</dt><dd>Unplanned: {esc(', '.join(unplanned))}</dd>")
        else:
            kv_rows.append(f"<dt>Plan drift</dt><dd>All touched files declared in {esc(plan_drift['plan'])}</dd>")
    if "prod_lines" in result:
        tag = " (test/docs only)" if result.get("test_or_docs_only") else ""
        kv_rows.append(
            f"<dt>Diff split</dt><dd>prod {result['prod_lines']} / test {result.get('test_lines', 0)} / doc {result.get('doc_lines', 0)}{tag}</dd>"
        )
    history = result.get("history")
    if isinstance(history, dict) and history.get("commits"):
        h_parts = [f"{c['sha']} ({c['prod_lines']}/{c['test_lines']}/{c['doc_lines']})" for c in history["commits"]]
        kv_rows.append(
            f"<dt>History</dt><dd>zero-prod streak {history.get('zero_prod_streak', 0)}: {esc(', '.join(h_parts))}</dd>"
        )
    align_html = f'<div class="box"><div class="sec-title">Course &amp; Plan Alignment</div><dl class="kv">{"".join(kv_rows)}</dl></div>'

    # 3. Area Impact bars box
    max_churn = max(((a["added"] + a["deleted"]) for a in areas), default=1) or 1
    area_rows = []
    for a in areas:
        churn = a["added"] + a["deleted"]
        pct = max(4, round(100 * churn / max_churn)) if churn else 4
        fword = "file" if a["files"] == 1 else "files"
        area_rows.append(
            f'<div class="area-row">'
            f'<span class="area-name" title="{esc(a["area"])}">{esc(a["area"])}</span>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{pct}%"></div></div>'
            f'<span class="mono">+{a["added"]}/-{a["deleted"]} ({a["files"]} {fword})</span>'
            f'</div>'
        )
    if not area_rows:
        empty_msg = "No mapped areas touched." if result["files_changed"] > 0 else "No files changed."
        area_rows.append(f'<span class="muted">{empty_msg}</span>')
    unmapped_html = ""
    if course is not None and course.get("unmapped_files"):
        chips = "".join(f'<span class="chip">{esc(u)}</span>' for u in course["unmapped_files"])
        unmapped_html = f'<div class="chips"><span class="muted">Unmapped:</span>{chips}</div>'
    area_title = "Course Area Impact" if course is not None else "Directory Impact (no specs/COURSE.md)"
    areas_html = f'<div class="box"><div class="sec-title">{area_title}</div><div class="areas">{"".join(area_rows)}</div>{unmapped_html}</div>'

    # 4. Tripwires & Shortcuts box
    trip_chips = []
    for t in trips:
        cls = "chip-warn" if t.get("pause") else "chip-caution"
        trip_chips.append(f'<span class="chip {cls}">{esc(t["label"])}</span>')
    for s in shortcuts:
        if s.get("has_trigger"):
            trip_chips.append(f'<span class="chip">{esc(s["marker"])}({esc(s["file"])}:{s["line"]})</span>')
    trips_body = f'<div class="chips">{"".join(trip_chips)}</div>' if trip_chips else '<span class="muted">No tripwires or shortcut markers triggered.</span>'
    trips_html = f'<div class="box"><div class="sec-title">Tripwires &amp; Shortcuts</div>{trips_body}</div>'

    # 5. Reviewers box
    rev_rows = []
    for r in revs:
        r_cls = "pill-warn" if r["drift"].lower().startswith("warn") else ("pill-caution" if r["verdict"].upper() == "CHANGES" else "pill-ok")
        rev_rows.append(
            f'<div class="rev">'
            f'<span class="rev-model">{esc(r["model"])}</span>'
            f'<span class="pill {r_cls}">{esc(r["verdict"])}</span>'
            f'<span class="rev-note">{esc(r["drift"])}</span>'
            f'</div>'
        )
    if fixes:
        rev_rows.append(f'<div class="rev"><span class="muted">Fixes: {esc(fixes)}</span></div>')
    revs_body = f'<div class="revs">{"".join(rev_rows)}</div>' if rev_rows else '<span class="muted">No reviewer verdicts supplied.</span>'
    revs_html = f'<div class="box"><div class="sec-title">Independent Reviewers</div>{revs_body}</div>'

    tpl = template_path.read_text(encoding="utf-8")
    return tpl.replace("{{title}}", f"Architecture & Course Drift ({pill_label})").replace(
        "{{body}}", "\n".join([metrics_html, align_html, areas_html, trips_html, revs_html])
    )
