from __future__ import annotations

import json
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.title = ""
        self.lang: str | None = None
        self.meta: dict[str, str] = {}
        self.canonical: str | None = None
        self.headings = {"h1": 0, "h2": 0, "h3": 0}
        self.image_count = 0
        self.images_with_alt = 0
        self.links: list[str] = []
        self.jsonld_blocks: list[str] = []
        self._in_title = False
        self._in_jsonld = False
        self._jsonld_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value for key, value in attrs}
        tag = tag.lower()

        if tag == "html":
            self.lang = attributes.get("lang")
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (attributes.get("name") or attributes.get("property") or "").lower()
            content = attributes.get("content")
            if name and content is not None:
                self.meta[name] = content.strip()
        elif tag == "link":
            rel = (attributes.get("rel") or "").lower().split()
            if "canonical" in rel and attributes.get("href"):
                self.canonical = attributes["href"]
        elif tag in self.headings:
            self.headings[tag] += 1
        elif tag == "img":
            self.image_count += 1
            if "alt" in attributes:
                self.images_with_alt += 1
        elif tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        elif tag == "script" and (
            attributes.get("type") or ""
        ).lower().split(";")[0].strip() == "application/ld+json":
            self._in_jsonld = True
            self._jsonld_parts = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
            self.title = "".join(self.title_parts).strip()
        elif tag == "script" and self._in_jsonld:
            self.jsonld_blocks.append("".join(self._jsonld_parts))
            self._jsonld_parts = []
            self._in_jsonld = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_jsonld:
            self._jsonld_parts.append(data)


def analyze_html(html: str, page_url: str) -> dict[str, object]:
    parser = PageParser()
    parser.feed(html)
    parser.close()

    description = parser.meta.get("description", "")
    robots = parser.meta.get("robots", "")
    viewport = parser.meta.get("viewport", "")
    jsonld_valid = 0
    for block in parser.jsonld_blocks:
        try:
            json.loads(block)
        except (json.JSONDecodeError, TypeError):
            continue
        jsonld_valid += 1

    page_host = (urlsplit(page_url).hostname or "").lower()
    internal_links: list[str] = []
    external_links: list[str] = []
    for href in parser.links:
        absolute = urljoin(page_url, href)
        parts = urlsplit(absolute)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            continue
        if parts.hostname.lower() == page_host:
            internal_links.append(absolute)
        else:
            external_links.append(absolute)

    alt_coverage = (
        round(parser.images_with_alt / parser.image_count * 100)
        if parser.image_count
        else 100
    )
    noindex = any(token.strip().lower() == "noindex" for token in robots.split(","))
    if noindex:
        robots_evidence = "Robots meta contains noindex."
    elif robots:
        robots_evidence = "Robots meta does not contain noindex."
    else:
        robots_evidence = "No robots meta found; default indexing behavior applies."
    criteria = [
        (bool(parser.title), "A title is present.", "Add a descriptive page title."),
        (
            50 <= len(parser.title) <= 60,
            f"Title length is {len(parser.title)} characters.",
            "Aim for a concise title of about 50–60 characters.",
        ),
        (
            50 <= len(description) <= 160,
            f"Meta description length is {len(description)} characters.",
            "Add a useful meta description of about 50–160 characters.",
        ),
        (
            bool(parser.canonical),
            "A canonical link is present." if parser.canonical else "No canonical link was found.",
            "Add a canonical URL when this page has a preferred URL.",
        ),
        (
            not noindex,
            robots_evidence,
            "Review the robots directive; this page may be excluded from indexing.",
        ),
        (
            bool(viewport),
            "A viewport meta tag is present.",
            "Add a viewport meta tag for responsive rendering.",
        ),
        (
            bool(parser.lang),
            f"HTML language is {parser.lang}." if parser.lang else "HTML language is missing.",
            "Set the document language on the html element.",
        ),
        (
            parser.headings["h1"] == 1,
            f"Found {parser.headings['h1']} H1 heading(s).",
            "Use one clear H1 heading to describe the page.",
        ),
        (
            alt_coverage == 100,
            f"{alt_coverage}% of images have an alt attribute.",
            "Add appropriate alt text to images that convey information.",
        ),
        (
            bool(parser.jsonld_blocks) and jsonld_valid == len(parser.jsonld_blocks),
            f"{jsonld_valid} of {len(parser.jsonld_blocks)} JSON-LD block(s) parsed."
            if parser.jsonld_blocks
            else "No JSON-LD blocks were found.",
            "Add valid JSON-LD only when structured data is appropriate for the page.",
        ),
    ]

    points = 0
    recommendations: list[dict[str, object]] = []
    for passed, evidence, suggestion in criteria:
        if passed:
            points += 10
        else:
            recommendations.append(
                {
                    "priority": "high" if "noindex" in evidence.lower() else "normal",
                    "recommendation": suggestion,
                    "evidence": evidence,
                    "affected_url": page_url,
                }
            )

    return {
        "url": page_url,
        "score": points,
        "score_note": "Weighted heuristic only; not a search ranking or Google score.",
        "score_method": {
            "points_per_check": 10,
            "checks": len(criteria),
            "maximum": len(criteria) * 10,
        },
        "title": parser.title,
        "meta_description": description or None,
        "canonical": urljoin(page_url, parser.canonical) if parser.canonical else None,
        "robots": robots or None,
        "viewport": viewport or None,
        "html_language": parser.lang,
        "headings": parser.headings,
        "images": {
            "total": parser.image_count,
            "with_alt_attribute": parser.images_with_alt,
            "alt_coverage_percent": alt_coverage,
        },
        "json_ld": {
            "blocks": len(parser.jsonld_blocks),
            "valid_blocks": jsonld_valid,
        },
        "links": {
            "internal": internal_links,
            "external": external_links,
            "targets_checked": False,
        },
        "recommendations": recommendations,
    }
