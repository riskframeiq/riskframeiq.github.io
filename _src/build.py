"""Builds the RiskFrameIQ site. Standard library only.

    python _src/build.py           write the pages
    python _src/build.py --check   also verify links, ids, headings and metadata

Templates understand three things:
    {{ key }}              value from site.json or the page header (HTML-escaped)
    {{> folder/file }}     include a file from _src
    {{#if key}} .. {{else}} .. {{/if}}
"""
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
SITE = json.loads((SRC / "site.json").read_text("utf-8"))


def read(name):
    return (SRC / name).read_text("utf-8")


def render(text, ctx):
    while "{{>" in text:
        text = re.sub(r"\{\{>\s*(\S+?)\s*\}\}", lambda m: read(m[1]).strip(), text)
    text = re.sub(
        r"\{\{#if (\w+)\}\}(.*?)(?:\{\{else\}\}(.*?))?\{\{/if\}\}",
        lambda m: m[2] if ctx.get(m[1]) else (m[3] or ""),
        text,
        flags=re.S,
    )
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: html.escape(str(ctx[m[1]])), text)


def load_page(path):
    """A page is a `key: value` header, a line of dashes, then its HTML."""
    head, body = path.read_text("utf-8").split("\n---\n", 1)
    meta = dict(line.split(": ", 1) for line in head.splitlines() if line.strip())
    return meta, body


def output_file(url_path):
    """/about/ is written to about/index.html, /404.html to 404.html."""
    return ROOT / (url_path + "index.html" if url_path.endswith("/") else url_path).lstrip("/")


def structured_data(ctx):
    org = {"@type": "Organization", "@id": SITE["url"] + "/#organization",
           "name": SITE["name"], "url": SITE["url"] + "/",
           "logo": SITE["url"] + "/assets/icon-180.png", "sameAs": [SITE["linkedin"]]}
    if SITE["email"]:
        org["email"] = SITE["email"]
    graph = [org]
    if ctx.get("service"):
        graph.append({"@type": "Service", "name": ctx["service"], "url": ctx["canonical"],
                      "description": ctx["description"], "provider": {"@id": org["@id"]}})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return '<script type="application/ld+json">' + data.replace("<", "\\u003c") + "</script>"


def build():
    layout, urls = read("partials/layout.html"), []
    for path in sorted((SRC / "pages").glob("*.html")):
        meta, body = load_page(path)
        ctx = {**SITE, **meta, "canonical": SITE["url"] + meta["path"]}
        page = render(layout.replace("{{ content }}", body), ctx)
        page = page.replace("<!-- structured-data -->", structured_data(ctx))
        # Mark the current page in the navigation.
        page = re.sub(rf'(<a data-nav href="{re.escape(meta["path"])}")', r'\1 aria-current="page"', page)
        page = page.replace(" data-nav", "")
        out = output_file(meta["path"])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, "utf-8", newline="\n")
        if not meta.get("noindex"):
            urls.append(ctx["canonical"])
        print("built", out.relative_to(ROOT).as_posix())
    entries = "".join(f"  <url><loc>{u}</loc></url>\n" for u in sorted(urls))
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n',
        "utf-8", newline="\n")
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n", "utf-8", newline="\n")


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.levels, self.names, self.problems = [], [], [], {}, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for key in ("href", "src"):
            if a.get(key):
                self.links.append(a[key])
        if re.fullmatch("h[1-6]", tag):
            self.levels.append(int(tag[1]))
        if tag == "img" and "alt" not in a:
            self.problems.append("img without alt")
        if "style" in a:
            self.problems.append("inline style (blocked by the CSP)")
        if tag == "meta":
            self.names[a.get("name") or a.get("property")] = a.get("content")
        for ref in (a.get("aria-labelledby", "") + " " + a.get("aria-controls", "")).split():
            self.links.append("#" + ref)


def check():
    problems, titles = [], set()
    for path in sorted((SRC / "pages").glob("*.html")):
        meta, _ = load_page(path)
        text = output_file(meta["path"]).read_text("utf-8")
        a = Audit()
        a.feed(text)
        found = list(a.problems)
        found += [f"duplicate id {i}" for i in set(a.ids) if a.ids.count(i) > 1]
        if a.levels.count(1) != 1:
            found.append("needs exactly one h1")
        found += [f"heading jumps h{x} to h{y}" for x, y in zip(a.levels, a.levels[1:]) if y > x + 1]
        for link in a.links:
            if link.startswith("#"):
                if link[1:] not in a.ids:
                    found.append(f"missing target {link}")
            elif link.startswith("/"):
                target = ROOT / link.split("#")[0].lstrip("/")
                if not (target.is_file() or (target / "index.html").is_file()):
                    found.append(f"broken link {link}")
        if not 50 <= len(a.names.get("description") or "") <= 165:
            found.append("description should be 50 to 165 characters")
        if meta["title"] in titles:
            found.append("duplicate title")
        titles.add(meta["title"])
        if "{{" in text:
            found.append("unrendered template tag")
        problems += [f"{meta['path']}: {p}" for p in found]
    print("\n".join(problems) or "check passed")
    return bool(problems)


if __name__ == "__main__":
    build()
    if "--check" in sys.argv:
        sys.exit(check())
