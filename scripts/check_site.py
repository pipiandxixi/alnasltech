#!/usr/bin/env python3
"""Check the static site's documents, local links, assets and sitemap offline."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://alnasltech.com"


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.ids = []
        self.references = []
        self.errors = []
        self.counts = Counter()
        self.canonical = None
        self.description = False
        self.language = False
        self.title = ""
        self.robots = ""
        self.structured_data = []
        self._in_title = False
        self._json_buffer = None
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        self.counts[tag] += 1
        if tag == "title":
            self._in_title = True
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self._json_buffer = ""
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "html":
            self.language = bool(attrs.get("lang"))
        if tag == "meta" and attrs.get("name") == "description":
            self.description = attrs.get("content", "").strip()
        if tag == "meta" and attrs.get("name") == "robots":
            self.robots = attrs.get("content", "")
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        if tag in {"a", "link"} and attrs.get("href"):
            # Canonicals describe the production URL, not a local dependency.
            if attrs.get("rel") != "canonical":
                self.references.append(attrs["href"])
        if tag in {"img", "script"} and attrs.get("src"):
            self.references.append(attrs["src"])
        if tag == "img" and "alt" not in attrs:
            self.errors.append("Image is missing an alt attribute")
        if tag == "img" and attrs.get("src") and not all(attrs.get(k) for k in ("width", "height")):
            self.errors.append(f"Image dimensions missing: {attrs['src']}")
        if attrs.get("target") == "_blank" and "noopener" not in attrs.get("rel", "").split():
            self.errors.append("New-tab link is missing rel=noopener")

    def handle_startendtag(self, tag, attributes):
        self.handle_starttag(tag, attributes)

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._json_buffer is not None:
            self._json_buffer += data

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._json_buffer is not None:
            try:
                data = json.loads(self._json_buffer)
                if not isinstance(data, dict) or data.get("@context") != "https://schema.org":
                    self.errors.append("Expected a schema.org JSON-LD object")
                else:
                    self.structured_data.extend(data.get("@graph", [data]))
            except json.JSONDecodeError as error:
                self.errors.append(f"Invalid JSON-LD: {error}")
            self._json_buffer = None


def main():
    paths = [ROOT / "index.html", ROOT / "404.html", *sorted((ROOT / "diskprune").rglob("*.html")), *sorted((ROOT / "captionaid").rglob("*.html"))]
    documents = {path.resolve(): Document(path) for path in paths}
    errors = []
    links = 0
    titles = Counter(doc.title.strip() for doc in documents.values())
    descriptions = Counter(doc.description for doc in documents.values())
    for path, doc in documents.items():
        issues = list(doc.errors)
        for tag in ("html", "head", "body", "main", "title", "h1"):
            if doc.counts[tag] != 1:
                issues.append(f"Expected one <{tag}>, found {doc.counts[tag]}")
        if not doc.language or not doc.description:
            issues.append("Missing document language or description")
        if not doc.title.strip() or titles[doc.title.strip()] != 1:
            issues.append("Document title must be nonempty and unique")
        if descriptions[doc.description] != 1:
            issues.append("Document description must be unique")
        duplicate_ids = [name for name, count in Counter(doc.ids).items() if count > 1]
        if duplicate_ids:
            issues.append(f"Duplicate ids: {duplicate_ids}")
        if path.name != "404.html":
            expected = ORIGIN + "/" + str(path.relative_to(ROOT).parent).strip(".")
            expected = expected.rstrip("/") + "/"
            if doc.canonical != expected:
                issues.append(f"Expected canonical {expected}, found {doc.canonical}")
            if "noindex" in doc.robots.lower():
                issues.append("Indexable page unexpectedly contains noindex")
            if path == ROOT / "index.html":
                sites = [node for node in doc.structured_data if node.get("@type") == "WebSite"]
                if len(sites) != 1 or sites[0].get("url") != doc.canonical or sites[0].get("name") != "alnasltech":
                    issues.append("Homepage WebSite data must match the canonical URL and brand")
            else:
                trails = [node for node in doc.structured_data if node.get("@type") == "BreadcrumbList"]
                if len(trails) != 1:
                    issues.append("Expected one breadcrumb trail")
                else:
                    items = trails[0].get("itemListElement", [])
                    if len(items) < 2 or [item.get("position") for item in items] != list(range(1, len(items) + 1)):
                        issues.append("Breadcrumbs need at least two sequential positions")
                    if not items or items[-1].get("item") != doc.canonical:
                        issues.append("Last breadcrumb must match the page canonical URL")
                    if any(not item.get("name") or not item.get("item", "").startswith(ORIGIN + "/") for item in items):
                        issues.append("Breadcrumb items need names and canonical site URLs")
        elif "noindex" not in doc.robots.lower():
            issues.append("Error page must be marked noindex")
        for reference in doc.references:
            url = urlsplit(reference)
            if url.scheme or url.netloc:
                if url.scheme not in {"http", "https", "mailto", "tel"}:
                    issues.append(f"Unexpected URL scheme: {reference}")
                continue
            links += 1
            target = (ROOT / unquote(url.path).lstrip("/")) if url.path.startswith("/") else (path.parent / unquote(url.path)) if url.path else path
            target = target.resolve()
            if not target.is_relative_to(ROOT):
                issues.append(f"Local reference escapes site root: {reference}")
                continue
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                issues.append(f"Missing local target: {reference}")
            elif url.fragment and (target not in documents or unquote(url.fragment) not in documents[target].ids):
                issues.append(f"Missing fragment target: {reference}")
        errors.extend(f"{path.relative_to(ROOT)}: {issue}" for issue in issues)

    sitemap = ET.parse(ROOT / "sitemap.xml")
    actual = {node.text for node in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    expected = {doc.canonical for doc in documents.values() if doc.canonical}
    if actual != expected:
        errors.append(f"Sitemap mismatch: {actual.symmetric_difference(expected)}")
    if (ROOT / "CNAME").read_text().strip() != urlsplit(ORIGIN).netloc:
        errors.append("CNAME does not match the site's canonical origin")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Passed: {len(documents)} pages, {links} local links/assets, metadata, JSON-LD and sitemap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
