#!/usr/bin/env python3
"""Build a public RSS 2.0 feed from explicitly eligible editorial HTML."""
import argparse
import json
import re
import subprocess
from datetime import datetime, date, time, timezone
from email.utils import format_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

BASE = "https://www.youpconsultoria.com/"
TZ = ZoneInfo("America/Sao_Paulo")
PREFIXES = {"artigo-": "Artigos", "coluna-": "Colunistas", "materia-": "Matérias"}
NS = {"atom": "http://www.w3.org/2005/Atom", "dc": "http://purl.org/dc/elements/1.1/", "media": "http://search.yahoo.com/mrss/"}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.schemas, self.canonical = {}, [], ""
        self.in_json, self.in_title, self.title, self.buffer = False, False, "", []
        self.in_head = True

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if not self.in_head:
            return
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key and a.get("content"):
                self.meta.setdefault(key.lower(), a["content"].strip())
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href") or ""
        elif tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.in_json, self.buffer = True, []
        elif tag == "title":
            self.in_title = True

    def handle_data(self, data):
        if self.in_json:
            self.buffer.append(data)
        if self.in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == "script" and self.in_json:
            try:
                self.schemas.append(json.loads("".join(self.buffer)))
            except (ValueError, TypeError):
                pass
            self.in_json = False
        if tag == "title":
            self.in_title = False
        if tag == "head":
            self.in_head = False

def nodes(value):
    if isinstance(value, list):
        for item in value:
            yield from nodes(item)
    elif isinstance(value, dict):
        yield value
        yield from nodes(value.get("@graph", []))

def as_date(value):
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return dt.replace(tzinfo=TZ) if dt.tzinfo is None else dt.astimezone(TZ)
    except ValueError:
        return None

def string(value):
    return value.strip() if isinstance(value, str) else ""

def image_url(value):
    if isinstance(value, list):
        return next((x for x in map(image_url, value) if x), "")
    if isinstance(value, dict):
        value = value.get("url") or value.get("contentUrl")
    value = string(value)
    if not value:
        return ""
    url = urljoin(BASE, value)
    parsed = urlsplit(url)
    return url if parsed.scheme == "https" and parsed.netloc and not parsed.username and not parsed.password else ""

def authors(value):
    if not isinstance(value, list):
        value = [value]
    return ", ".join(filter(None, (string(a.get("name")) if isinstance(a, dict) else string(a) for a in value)))

def extract(path, now, baseline, cutoff):
    category = next((cat for p, cat in PREFIXES.items() if path.name.startswith(p)), None)
    if not category or path.suffix != ".html":
        return None, "fora do escopo"
    parser = Metadata()
    html = path.read_text(encoding="utf-8-sig")
    parser.feed(html)
    m = parser.meta
    if "noindex" in m.get("robots", "").lower() or "noindex" in m.get("googlebot", "").lower():
        return None, "noindex"
    articles = [s for root in parser.schemas for s in nodes(root) if set(s.get("@type") if isinstance(s.get("@type"), list) else [s.get("@type")]) & {"Article", "NewsArticle", "BlogPosting", "OpinionNewsArticle"}]
    s = articles[0] if articles else {}
    if not s and m.get("og:type", "").lower() != "article":
        return None, "sem marcação editorial"
    expected = urljoin(BASE, path.name)
    canonical = urljoin(BASE, parser.canonical or m.get("og:url") or expected)
    if canonical != expected:
        return None, "canonical divergente"
    published = as_date(s.get("datePublished")) or as_date(m.get("article:published_time"))
    if not published:
        return None, "data de publicação ausente ou inválida"
    if published.date() < cutoff or (path.name in baseline and published.date() <= cutoff):
        return None, "acervo anterior"
    # The existing YOUP pages may carry a client-side publication-time redirect.
    # Honor explicit ISO timestamps in scripts with the known future redirect pattern.
    release = published
    for match in re.finditer(r"const\s+d\s*=\s*new\s+Date\(\s*['\"]([^'\"]+)['\"]\s*\)\s*;\s*if\s*\(\s*new\s+Date\(\s*\)\s*<\s*d\s*\)", html):
        guard = as_date(match.group(1))
        if guard:
            release = max(release, guard)
    if release > now:
        return None, "publicação futura"
    title = m.get("og:title") or string(s.get("headline")) or parser.title.strip()
    desc = m.get("og:description") or string(s.get("description")) or m.get("description", "")
    image = image_url(m.get("og:image")) or image_url(s.get("image"))
    if not title or not desc or not image:
        return None, "metadados essenciais incompletos"
    return {"title": title, "description": desc, "url": expected, "image": image,
            "author": authors(s.get("author")) or m.get("author", ""), "published": published,
            "category": category}, ""

def build(root, now, baseline, cutoff):
    entries, skipped = {}, {}
    for path in sorted(root.glob("*.html")):
        if not any(path.name.startswith(p) for p in PREFIXES):
            continue
        try:
            item, reason = extract(path, now, baseline, cutoff)
        except (ValueError, OSError, TypeError) as exc:
            item, reason = None, "erro de leitura: " + str(exc)
        if item:
            entries[item["url"]] = item
        else:
            skipped[reason] = skipped.get(reason, 0) + 1
    rss = ET.Element("rss", {"version": "2.0"})
    ch = ET.SubElement(rss, "channel")
    for tag, val in (("title", "YOUP Consultoria | Publicações"), ("link", BASE),
                     ("description", "Artigos, notícias e colunas de carreira, liderança e negócios."),
                     ("language", "pt-BR")):
        ET.SubElement(ch, tag).text = val
    ET.SubElement(ch, "{"+NS["atom"]+"}link", {"href": BASE+"rss.xml", "rel": "self", "type": "application/rss+xml"})
    for entry in sorted(entries.values(), key=lambda x: (x["published"], x["url"]), reverse=True):
        item = ET.SubElement(ch, "item")
        for tag in ("title", "description"):
            ET.SubElement(item, tag).text = entry[tag]
        ET.SubElement(item, "link").text = entry["url"]
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = entry["url"]
        ET.SubElement(item, "pubDate").text = format_datetime(entry["published"].astimezone(timezone.utc), usegmt=True)
        ET.SubElement(item, "category").text = entry["category"]
        if entry["author"]:
            ET.SubElement(item, "{"+NS["dc"]+"}creator").text = entry["author"]
        ET.SubElement(item, "{"+NS["media"]+"}content", {"url": entry["image"], "medium": "image"})
        ET.SubElement(item, "{"+NS["media"]+"}thumbnail", {"url": entry["image"]})
    ET.indent(rss, space="  ")
    return ET.ElementTree(rss), {"included": len(entries), "skipped": skipped}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--output", type=Path, default=Path("rss.xml"))
    p.add_argument("--baseline-ref", required=True)
    p.add_argument("--cutoff", required=True, type=date.fromisoformat)
    p.add_argument("--now", help="ISO timestamp for reproducible tests")
    a = p.parse_args()
    now = as_date(a.now) if a.now else datetime.now(TZ)
    if now is None:
        p.error("invalid --now")
    baseline = set(subprocess.check_output(["git", "-C", str(a.root), "ls-tree", "-z", "--name-only", a.baseline_ref], text=True).split("\0"))
    feed, stats = build(a.root, now, baseline, a.cutoff)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.output.with_name(a.output.name + ".tmp")
    feed.write(tmp, encoding="utf-8", xml_declaration=True)
    ET.parse(tmp)
    tmp.replace(a.output)
    print(json.dumps(stats, ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
