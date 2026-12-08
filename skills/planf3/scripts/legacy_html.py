#!/usr/bin/env python3
"""Read-only extraction from legacy Plan F3 HTML plans: elements, metadata, task markers, criteria, amendments.

Used by plan.py convert, spec_guard and check_drift. It validates nothing: plans are Markdown now
(specs/<name>.plan.md, checked by plan.py validate).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

# HTML void elements never own descendants in the contract tree.
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


@dataclass(eq=False)
class Element:
    tag: str
    attrs: dict[str, str]
    line: int
    column: int
    parent: Element | None
    text_parts: list[str] = field(default_factory=list)
    nested_list_at: int | None = None  # len(text_parts) when the first nested ul/ol opened

    @property
    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    @property
    def text(self) -> str:
        return normalize_text("".join(self.text_parts))

    def within(self, ancestor: Element | None) -> bool:
        parent = self.parent
        while parent is not None:
            if parent is ancestor:
                return True
            parent = parent.parent
        return False


class PlanParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: dict[str, tuple[int, int]] = {}
        self.elements: list[Element] = []
        self.element_stack: list[Element] = []
        self.title_parts: list[str] = []
        self.in_title = False
        self.in_meta = False
        self.meta_depth = 0
        self.meta_key: list[str] | None = None
        self.meta_pending_key = ""
        self.meta_value: list[str] | None = None
        self.metadata: dict[str, str] = {}

    @staticmethod
    def attrs_dict(attrs: list[tuple[str, str | None]]) -> dict[str, str]:
        return {key.lower(): value or "" for key, value in attrs}

    def close_implied_elements(self, tag: str) -> None:
        """Close optional list/table siblings without crossing a nested container."""
        if tag in {"dt", "dd"}:
            siblings, boundaries = {"dt", "dd"}, {"dl", "table", "td", "th", "html"}
        elif tag == "li":
            siblings, boundaries = {"li"}, {"ul", "ol", "menu", "table", "html"}
        elif tag in {"td", "th"}:
            siblings, boundaries = {"td", "th"}, {"tr", "table", "html"}
        elif tag == "tr":
            siblings, boundaries = {"tr"}, {"table", "html"}
        elif tag in {"thead", "tbody", "tfoot"}:
            siblings, boundaries = {"thead", "tbody", "tfoot"}, {"table", "html"}
        else:
            return
        for element in reversed(self.element_stack):
            if element.tag in siblings:
                self.handle_endtag(element.tag)
                break
            if element.tag in boundaries:
                break

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        self.close_implied_elements(tag)
        values = self.attrs_dict(attrs)
        line, column = self.getpos()
        if tag in {"ul", "ol"}:
            for ancestor in self.element_stack:
                if ancestor.nested_list_at is None:
                    ancestor.nested_list_at = len(ancestor.text_parts)
        element = Element(tag, values, line, column + 1, self.element_stack[-1] if self.element_stack else None)
        self.elements.append(element)
        if tag not in VOID_TAGS:
            self.element_stack.append(element)

        element_id = values.get("id")
        if element_id:
            self.ids.setdefault(element_id, (line, column + 1))
        if tag == "title" and not any(ancestor.tag == "svg" for ancestor in self.element_stack):
            self.in_title = True

        classes = set(values.get("class", "").split())
        if tag == "details" and "meta" in classes:
            self.in_meta = True
            self.meta_depth = 1
        elif self.in_meta and tag not in VOID_TAGS:
            self.meta_depth += 1
        if self.in_meta and tag == "dt":
            self.meta_key = []
        if self.in_meta and tag == "dd":
            self.meta_value = []

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        for index in range(len(self.element_stack) - 1, -1, -1):
            if self.element_stack[index].tag == tag:
                # Finalize captures for omitted child end tags before closing their parent.
                while len(self.element_stack) > index + 1:
                    self.handle_endtag(self.element_stack[-1].tag)
                self.element_stack.pop()
                break
        if tag == "title":
            self.in_title = False
        if self.in_meta and tag == "dt" and self.meta_key is not None:
            self.meta_pending_key = normalize_text("".join(self.meta_key))
            self.meta_key = None
        if self.in_meta and tag == "dd" and self.meta_value is not None:
            key = self.meta_pending_key
            if key:
                self.metadata[key] = normalize_text("".join(self.meta_value))
            self.meta_pending_key = ""
            self.meta_value = None
        if tag == "details" and self.in_meta and self.meta_depth == 1:
            self.in_meta = False
            self.meta_depth = 0
        elif self.in_meta and tag not in VOID_TAGS:
            self.meta_depth -= 1

    def handle_data(self, data: str) -> None:
        for element in self.element_stack:
            element.text_parts.append(data)
        if self.in_title:
            self.title_parts.append(data)
        if self.meta_key is not None:
            self.meta_key.append(data)
        if self.meta_value is not None:
            self.meta_value.append(data)


def normalize_text(value: str) -> str:
    return " ".join(value.split()).strip()


STATUS_TOKEN = re.compile(r"\[(|wip|x|f)\]", re.I)


def own_status(parser: PlanParser, element: Element | None) -> str:
    """Return the element's own status ('', 'wip', 'x', 'f'), or 'unmarked', ignoring nested list items."""
    if element is None:
        return "unmarked"
    for candidate in parser.elements:
        if candidate.tag == "code" and "status" in candidate.classes and candidate.within(element):
            if element.tag == "li" and nearest(candidate, {"li"}) is not element:
                continue
            match = STATUS_TOKEN.fullmatch(candidate.text)
            if match:
                return match.group(1).lower()
            break
    own = element.text_parts[:element.nested_list_at] if element.tag == "li" else element.text_parts
    match = STATUS_TOKEN.match(normalize_text("".join(own)))
    return match.group(1).lower() if match else "unmarked"


def nearest(element: Element, tags: set[str]) -> Element | None:
    parent = element.parent
    while parent is not None and parent.tag not in tags:
        parent = parent.parent
    return parent


def first_descendant(parser: PlanParser, ancestor: Element, tag: str) -> Element | None:
    return next((element for element in parser.elements if element.tag == tag and element.within(ancestor)), None)


def task_status(parser: PlanParser, task: Element) -> str:
    return own_status(parser, first_descendant(parser, task, "h4"))


def criteria_text(parser: PlanParser) -> dict[str, str]:
    return {element.attrs.get("id", ""): element.text for element in parser.elements if "criterion" in element.classes}


def amendment_entries(parser: PlanParser) -> list[tuple[str, str, str]]:
    """Return (full text, header, body) per amendment in order; header/body keep word breaks across tags."""
    section = next((element for element in parser.elements
                    if element.tag == "section" and element.attrs.get("id") == "amendments"), None)
    if section is None:
        return []
    entries = []
    for details in (element for element in parser.elements if element.tag == "details" and element.within(section)):
        summary = first_descendant(parser, details, "summary")
        spaced = normalize_text(" ".join(details.text_parts))
        header = normalize_text(" ".join(summary.text_parts)) if summary is not None else ""
        body = spaced[len(header):] if header and spaced.startswith(header) else spaced
        entries.append((details.text, header, body))
    return entries
