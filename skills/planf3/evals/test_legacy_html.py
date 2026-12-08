"""Extraction checks for legacy_html.py, the read-only reader of legacy Plan F3 HTML plans; standard library only."""

from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "legacy_html.py"
SPEC = importlib.util.spec_from_file_location("legacy_html", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
legacy = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = legacy
SPEC.loader.exec_module(legacy)

METADATA = {"created", "modified", "commits", "agent name", "session id", "back refs", "forward refs"}


def plan() -> str:
    """Independent fixture in the legacy HTML plan shape."""
    return """<!doctype html><html lang="en"><head><title>Pagination</title></head><body>
<details class="meta"><summary>Metadata</summary><dl>
<dt>created</dt><dd>2026-01-01T00:00:00Z</dd><dt>modified</dt><dd>None</dd>
<dt>commits</dt><dd>None</dd><dt>agent name</dt><dd>Fixture</dd>
<dt>session id</dt><dd>Fixture</dd><dt>back refs</dt><dd>None</dd>
<dt>forward refs</dt><dd>None</dd></dl></details>
<section id="acceptance"><ul>
<li class="criterion" id="ac-default">Missing pageSize   yields 20.</li>
</ul></section>
<section id="phases"><div class="phase"><h3>Phase 1</h3>
<div class="task" id="task-parser"><h4>Parse page size</h4>
<ul class="checklist"><li>[] Implement parser.</li></ul>
<div class="verification" id="verify-parser"><dl>
<dt>Cases</dt><dd class="cases">null returns 20.</dd>
<dt>Evidence</dt><dd class="evidence">Not run.</dd>
</dl></div></div></div></section>
<section id="amendments"></section></body></html>"""


def parse(source: str):
    parser = legacy.PlanParser()
    parser.feed(source)
    parser.close()
    return parser


def element(parser, element_id: str):
    return next(item for item in parser.elements if item.attrs.get("id") == element_id)


class ExtractionTests(unittest.TestCase):
    def test_metadata_title_and_criteria(self) -> None:
        parser = parse(plan())
        self.assertEqual(set(parser.metadata), METADATA)
        self.assertEqual(parser.metadata["created"], "2026-01-01T00:00:00Z")
        self.assertEqual("".join(parser.title_parts), "Pagination")
        self.assertEqual(legacy.criteria_text(parser), {"ac-default": "Missing pageSize yields 20."})
        self.assertIn("acceptance", parser.ids)

    def test_svg_titles_stay_out_of_the_plan_title(self) -> None:
        figure = '<figure><svg><title>Flow</title></svg></figure><section id="acceptance">'
        parser = parse(plan().replace('<section id="acceptance">', figure))
        self.assertEqual("".join(parser.title_parts), "Pagination")

    def test_optional_definition_end_tags_preserve_field_text_and_metadata(self) -> None:
        parser = parse(plan().replace("</dt>", "").replace("</dd>", ""))
        cases = next(item for item in parser.elements if "cases" in item.classes)
        self.assertEqual(cases.text, "null returns 20.")
        self.assertEqual(parser.metadata["created"], "2026-01-01T00:00:00Z")

    def test_implied_end_tags_respect_nested_list_and_table_scopes(self) -> None:
        parser = parse('<dl><dd id="outer-value">Outer<dl><dt>Inner<dd id="inner-value">Value</dl>Tail</dl>'
                       '<table><tbody><tr id="outer-row"><td id="outer-cell">Before'
                       '<table><tbody><tr id="inner-row"><td>Inner</table>After'
                       '<td id="next-cell">Next</table>')
        self.assertTrue(element(parser, "inner-value").within(element(parser, "outer-value")))
        self.assertEqual(element(parser, "outer-value").text, "OuterInnerValueTail")
        self.assertTrue(element(parser, "inner-row").within(element(parser, "outer-cell")))
        self.assertTrue(element(parser, "next-cell").within(element(parser, "outer-row")))
        self.assertEqual(element(parser, "outer-cell").text, "BeforeInnerAfter")

    def test_metadata_void_tags_do_not_leak(self) -> None:
        for line_break in ("<br>", "<br/>", "<br />"):
            with self.subTest(line_break=line_break):
                parser = parse(plan().replace("<dd>Fixture</dd>", f"<dd>Fixture{line_break}agent</dd>", 1))
                self.assertFalse(parser.in_meta)
                self.assertEqual(set(parser.metadata), METADATA)
                self.assertEqual(parser.metadata["agent name"], "Fixtureagent")

    def test_task_status_reads_only_its_own_heading(self) -> None:
        for heading, expected in (('<h4>Parse page size</h4>', "unmarked"),
                                  ('<h4><code class="status">[]</code> Parse page size</h4>', ""),
                                  ('<h4><code class="status">[x]</code> Parse page size</h4>', "x"),
                                  ('<h4>[f] Parse page size</h4>', "f")):
            with self.subTest(heading=heading):
                source = plan().replace('<h4>Parse page size</h4>', heading).replace(
                    '<li>[] Implement parser.</li>', '<li><code class="status">[x]</code> Implement parser.</li>')
                parser = parse(source)
                self.assertEqual(legacy.task_status(parser, element(parser, "task-parser")), expected)

    def test_checklist_item_status_ignores_nested_items(self) -> None:
        for item, expected in (('<li><ul><li>[x] Sub-step.</li></ul>Implement parser.</li>', "unmarked"),
                               ('<li>[x] Validate integration<ul><li>[ ] Validate</li></ul></li>', "x")):
            with self.subTest(item=item):
                parser = parse(plan().replace('<li>[] Implement parser.</li>', item))
                outer = next(e for e in parser.elements if e.tag == "li" and e.parent is not None
                             and "checklist" in e.parent.classes)
                self.assertEqual(legacy.own_status(parser, outer), expected)

    def test_amendment_entries_split_header_and_body(self) -> None:
        source = plan().replace('<section id="amendments"></section>',
                                '<section id="amendments"><details><summary>2026-01-04 change</summary>'
                                '<p>ac-default raised because product asked.</p></details>'
                                '<details><summary>2026-01-05</summary><p>Second.</p></details></section>')
        entries = legacy.amendment_entries(parse(source))
        self.assertEqual([(header, body.strip()) for _, header, body in entries],
                         [("2026-01-04 change", "ac-default raised because product asked."),
                          ("2026-01-05", "Second.")])
        self.assertEqual(legacy.amendment_entries(parse(re.sub(r'<section id="amendments">.*?</section>', "", source))), [])


if __name__ == "__main__":
    unittest.main()
