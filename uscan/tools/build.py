#!/usr/bin/env python3
"""Build the shared shell around the generated uscan report pages.

The report data (feed sections, tables and rows) is produced by uscan and
search_vulns. This script owns everything around that data: document metadata,
project and feed navigation, page intro, table affordances, and the footer.

Usage:
    python3 tools/build.py
    python3 tools/build.py --check
    python3 tools/build.py --source raw/ --output public/

The input may be either the original uscan HTML or pages already processed by
this script. Running it again is a no-op.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = Path(__file__).with_name("site.json")

LEGEND = """        <ul class="legend" aria-label="Package status legend">
          <li><span class="legend__symbol" data-status="current" aria-hidden="true">&#10003;</span> Current</li>
          <li><span class="legend__symbol" data-status="not-current" aria-hidden="true">&#10007;</span> Not current</li>
          <li><span class="legend__symbol" data-status="indeterminable" aria-hidden="true">?</span> Indeterminable</li>
          <li><span class="legend__symbol" data-status="no-watch" aria-hidden="true">!</span> No watch file</li>
          <li><span class="legend__symbol" data-status="variable" aria-hidden="true">=</span> Variable</li>
          <li><span class="legend__symbol" data-status="not-applicable" aria-hidden="true">&ndash;</span> Not applicable</li>
        </ul>"""

TABLE_RE = re.compile(r'<table id="(?P<id>[^"]+Table)"(?P<attrs>[^>]*)>')
TH_RE = re.compile(r"<th\b([^>]*)>")
EMAIL_TAG_RE = re.compile(r"<([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+)>")


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def description_for(subject: str) -> str:
    return (
        f"Package versions in {subject} compared with their upstream releases, "
        "including maintenance status, known CVEs and uscan watch-file warnings."
    )


def extract_analytics(text: str, fallback: str | None) -> str | None:
    match = re.search(r"gtag/js\?id=(G-[A-Z0-9]+)", text)
    return match.group(1) if match else fallback


def feed_links_from_html(text: str) -> list[dict[str, str | None]]:
    """Read feed anchors from either the old header or the new feed nav."""
    soup = BeautifulSoup(text, "html.parser")

    feed_nav = soup.select_one("nav.feed-nav")
    if feed_nav:
        links: list[dict[str, str | None]] = []
        for anchor in feed_nav.select('a[href^="#"]'):
            clone = BeautifulSoup(str(anchor), "html.parser").find("a")
            for extra in clone.select(".flag, .visually-hidden"):
                extra.decompose()
            label = clone.get_text(" ", strip=True)
            if label:
                links.append(
                    {
                        "href": anchor.get("href"),
                        "label": label,
                        "unmaintained": anchor.get("title"),
                    }
                )
        return links

    navs = soup.find_all("nav")
    if len(navs) < 2:
        return []

    links = []
    current: dict[str, str | None] | None = None
    for tag in navs[1].find_all(["a", "img"]):
        if tag.name == "a":
            href = tag.get("href") or ""
            link_id = tag.get("id") or ""
            if not href.startswith("#"):
                continue
            if link_id.endswith("ChartLink") or href.endswith("Chart"):
                continue
            current = {
                "href": href,
                "label": tag.get_text(" ", strip=True),
                "unmaintained": None,
            }
            links.append(current)
        elif tag.name == "img" and current is not None:
            src = tag.get("src") or ""
            if "exclamation.png" in src:
                current["unmaintained"] = tag.get("title") or "no maintainers"

    return links


def render_project_nav(current_file: str, config: dict) -> str:
    primary = []
    more = []
    for project in config["projects"]:
        current = ' aria-current="page"' if project["href"] == current_file else ""
        if project["primary"]:
            primary.append(
                f'              <li><a href="{project["href"]}"{current}>'
                f'{project["short"]}</a></li>'
            )
        else:
            more.append(
                f'                    <li><a href="{project["href"]}"{current}>'
                f'{project["label"]}</a></li>'
            )

    return "\n".join(
        [
            '          <nav class="project-nav" aria-label="Projects">',
            '            <span class="nav-label">Projects</span>',
            '            <ul class="nav-list">',
            *primary,
            "              <li>",
            '                <details class="nav-more">',
            "                  <summary>All versions</summary>",
            '                  <ul class="nav-more__panel">',
            *more,
            "                  </ul>",
            "                </details>",
            "              </li>",
            "            </ul>",
            "          </nav>",
        ]
    )


def render_feed_nav(links: list[dict[str, str | None]]) -> str:
    if not links:
        return ""

    items = []
    for link in links:
        note = link["unmaintained"]
        classes = ""
        suffix = ""
        title = ""
        if note:
            classes = ' class="is-unmaintained"'
            title = f' title="{note}"'
            suffix = (
                '<span class="flag" aria-hidden="true">!</span>'
                f'<span class="visually-hidden"> ({note})</span>'
            )
        items.append(
            f'            <li><a href="{link["href"]}"{classes}{title}>'
            f'{link["label"]}{suffix}</a></li>'
        )

    return "\n".join(
        [
            '        <nav class="feed-nav" aria-label="Package feeds">',
            '          <span class="nav-label">Feeds</span>',
            '          <ul class="nav-list">',
            *items,
            '            <li class="nav-kebab" hidden>',
            '              <details class="nav-kebab__details">',
            '                <summary aria-label="Counter options" title="Counter options"><span aria-hidden="true">&#8942;</span></summary>',
            '                <div class="nav-kebab__panel">',
            "                  <fieldset>",
            "                    <legend>Feed counters</legend>",
            '                    <label><input type="checkbox" data-counter-type="notCurrent" checked> Not current</label>',
            '                    <label><input type="checkbox" data-counter-type="indeterminable"> Indeterminable</label>',
            '                    <label><input type="checkbox" data-counter-type="noWatchFile"> No watch file</label>',
            "                  </fieldset>",
            "                </div>",
            "              </details>",
            "            </li>",
            "          </ul>",
            "        </nav>",
        ]
    )


def render_head(title: str, description: str, ga_id: str | None) -> str:
    analytics = ""
    if ga_id and ga_id.startswith("G-"):
        analytics = f"""
    <script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', '{ga_id}');
    </script>"""

    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="color-scheme" content="light dark">
    <meta name="theme-color" content="#173433" media="(prefers-color-scheme: light)">
    <meta name="theme-color" content="#0c1211" media="(prefers-color-scheme: dark)">
    <title>{title} &middot; uscan</title>
    <meta name="description" content="{description}">
    <link rel="icon" href="favicon.svg" type="image/svg+xml">
    <link rel="stylesheet" href="css/uscan.css">
    <script src="js/site.js" defer></script>{analytics}
  </head>"""


def render_header(
    current_file: str,
    links: list[dict[str, str | None]],
    indent: str,
    config: dict,
) -> str:
    lines = [
        f'{indent}<a class="skip-link" href="#main">Skip to content</a>',
        f'{indent}<header class="site-header">',
        f"{indent}  <div class=\"site-header__inner\">",
        f"{indent}    <div class=\"site-header__top\">",
        f'{indent}      <a class="site-title" href="index.html">',
        f'{indent}        <span class="site-title__mark" aria-hidden="true">u</span>',
        f'{indent}        <span class="site-title__text">',
        f'{indent}          <span class="site-title__name">uscan</span>',
        f'{indent}          <span class="site-title__sub">upstream version tracker</span>',
        f"{indent}        </span>",
        f"{indent}      </a>",
        render_project_nav(current_file, config),
        f"{indent}    </div>",
        render_feed_nav(links),
        f"{indent}  </div>",
        f"{indent}</header>",
    ]
    return "\n".join(line for line in lines if line)


def render_intro(heading: str, description: str, indent: str) -> str:
    lines = [
        f'{indent}<main id="main">',
        f'{indent}  <div class="page-intro">',
        f"{indent}    <h1>{heading}</h1>",
        f'{indent}    <p class="lede">{description}</p>',
        LEGEND,
        f"{indent}  </div>",
        f"{indent}  <!-- Package rows are generated by uscan/search_vulns. -->",
    ]
    return "\n".join(lines)


def footer_paragraphs_from_old(inner: str) -> list[str]:
    parts = [
        part.strip()
        for part in re.split(r"\s*<br>\s*", inner.strip())
        if part.strip()
    ]
    paragraphs = []
    for part in parts:
        update = re.fullmatch(r"Last update:\s*(.+)", part, flags=re.S)
        if update:
            stamp = update.group(1).strip()
            try:
                parsed = datetime.strptime(stamp, "%a, %d %b %Y %H:%M:%S %Z")
                iso = parsed.strftime("%Y-%m-%dT%H:%M:%SZ")
                paragraphs.append(
                    f'<p class="updated">Last updated '
                    f'<time datetime="{iso}">{stamp}</time></p>'
                )
            except ValueError:
                paragraphs.append(
                    f'<p class="updated">Last update: {stamp}</p>'
                )
        else:
            paragraphs.append(f"<p>{part}</p>")
    return paragraphs


def footer_paragraphs_from_new(footer: str) -> list[str]:
    inner_match = re.search(
        r'<div class="site-footer__inner">(.*?)</div>', footer, flags=re.S
    )
    if not inner_match:
        raise ValueError("new footer has no inner container")

    paragraphs = [
        paragraph.strip()
        for paragraph in re.findall(
            r"<p\b[^>]*>.*?</p>", inner_match.group(1), flags=re.S
        )
    ]
    paragraphs = [
        paragraph
        for paragraph in paragraphs
        if 'class="back-to-top"' not in paragraph
    ]
    return paragraphs


def render_footer(paragraphs: list[str]) -> str:
    paragraphs = [
        paragraph
        for paragraph in paragraphs
        if 'class="back-to-top"' not in paragraph
    ]
    paragraphs.append('<p class="back-to-top"><a href="#top">Back to top</a></p>')
    lines = [
        '    <footer class="site-footer">',
        '      <div class="site-footer__inner">',
        *[f"        {paragraph}" for paragraph in paragraphs],
        "      </div>",
        "    </footer>",
    ]
    return "\n".join(lines)


def normalize_table_open(match: re.Match[str]) -> str:
    table_id = match.group("id")
    summary_id = table_id[: -len("Table")]
    attrs = re.sub(r'\s+aria-labelledby="[^"]*"', "", match.group("attrs"))
    return f'<table id="{table_id}" aria-labelledby="{summary_id}"{attrs}>'


def wrap_tables(text: str) -> str:
    """Wrap each data table once and add its feed label."""
    result: list[str] = []
    position = 0

    for match in TABLE_RE.finditer(text):
        if match.start() < position:
            continue
        close = text.index("</table>", match.end())
        prefix = text[: match.start()]
        already_wrapped = prefix.rfind('<div class="table-wrap">') > prefix.rfind(
            "</div>"
        )

        result.append(text[position : match.start()])
        if already_wrapped:
            result.append(normalize_table_open(match))
        else:
            result.append(
                '<div class="table-wrap">\n'
                "        " + normalize_table_open(match)
            )
        result.append(text[match.end() : close])
        result.append("</table>")
        if not already_wrapped:
            result.append("\n      </div>")
        position = close + len("</table>")

    result.append(text[position:])
    return "".join(result)


def add_header_attributes(text: str) -> str:
    def fix(match: re.Match[str]) -> str:
        attrs = match.group(1).strip().replace("HeaderUptream", "HeaderUpstream")
        id_match = re.search(r'\bid="([^"]+)"', attrs)
        if id_match:
            table_id = id_match.group(1)
            if "data-sort=" not in attrs:
                if table_id.endswith("HeaderStatus"):
                    attrs = attrs.replace(
                        f'id="{table_id}"', f'data-sort="status" id="{table_id}"'
                    )
                elif re.search(r"Header(?:Tickets|Patchwork)$", table_id):
                    attrs = attrs.replace(
                        f'id="{table_id}"', f'data-sort="none" id="{table_id}"'
                    )
        if "scope=" not in attrs:
            attrs = f'scope="col" {attrs}'
        return f"<th {attrs}>"

    return TH_RE.sub(fix, text)


def escape_broken_markup(text: str) -> str:
    """Escape values that the report generator leaves as fake tags."""
    text = EMAIL_TAG_RE.sub(r"&lt;\1&gt;", text)
    return text.replace("<none>", "&lt;none&gt;")


def build_page(path: Path, config: dict) -> str:
    text = path.read_text(encoding="utf-8")

    # Keep analytics only where the generated page already used it.
    ga_id = extract_analytics(text, None)
    links = feed_links_from_html(text)

    meta = config["pages"].get(path.name)
    if meta:
        heading = meta["heading"]
        subject = meta["subject"]
    else:
        heading_match = re.search(r"<h1[^>]*>(.*?)</h1>", text, flags=re.S)
        heading = (
            BeautifulSoup(heading_match.group(1), "html.parser").get_text(
                " ", strip=True
            )
            if heading_match
            else path.stem.replace("-", " ").title()
        )
        subject = re.sub(r"\s+upstream versions.*$", "", heading)
    description = description_for(subject)

    text = re.sub(
        r"(?is)^<!doctype html>.*?</head>",
        lambda _: render_head(heading, description, ga_id),
        text,
        count=1,
    )

    new_header = re.compile(
        r'\n(?P<indent>[ \t]*)(?:<a class="skip-link"[^>]*>.*?</a>\s*)?'
        r'<header class="site-header">.*?</header>',
        re.S,
    )
    old_header = re.compile(
        r"\n(?P<indent>[ \t]*)<header>.*?</header>", re.S
    )
    header_match = new_header.search(text) or old_header.search(text)
    if not header_match:
        raise ValueError(f"{path.name}: no header found")

    header_indent = header_match.group("indent")
    header = render_header(path.name, links, header_indent, config)
    text = text[: header_match.start()] + "\n" + header + text[header_match.end() :]

    intro_re = re.compile(
        r'(?P<indent>[ \t]*)<main id="main">\s*'
        r'<div class="page-intro">.*?</div>\s*'
        r'(?:<!-- Package rows are generated by uscan/search_vulns\. -->)?'
        r'(?P<tail>\s*)',
        re.S,
    )
    intro_match = intro_re.search(text)
    if intro_match:
        intro = render_intro(heading, description, intro_match.group("indent"))
        text = (
            text[: intro_match.start()]
            + intro
            + intro_match.group("tail")
            + text[intro_match.end() :]
        )
    else:
        intro = render_intro(heading, description, header_indent)
        text = text.replace("</header>", "</header>\n" + intro, 1)

    old_footer = re.compile(
        r"\n(?P<indent>[ \t]*)<footer>\n(?P<inner>.*?)\n[ \t]*</footer>",
        re.S,
    )
    old_footer_match = old_footer.search(text)
    if old_footer_match:
        paragraphs = footer_paragraphs_from_old(old_footer_match.group("inner"))
        footer = render_footer(paragraphs)
        closing = "" if "</main>" in text else "</main>\n"
        text = (
            text[: old_footer_match.start()]
            + "\n"
            + old_footer_match.group("indent")
            + closing
            + footer
            + text[old_footer_match.end() :]
        )
    else:
        new_footer = re.compile(
            r'\n(?P<indent>[ \t]*)<footer class="site-footer">.*?</footer>',
            re.S,
        )
        new_footer_match = new_footer.search(text)
        if not new_footer_match:
            raise ValueError(f"{path.name}: no footer found")
        paragraphs = footer_paragraphs_from_new(new_footer_match.group(0))
        footer = render_footer(paragraphs)
        closing = "" if "</main>" in text else "</main>\n"
        text = (
            text[: new_footer_match.start()]
            + "\n"
            + closing
            + footer
            + text[new_footer_match.end() :]
        )

    text = re.sub(
        r"(?m)^([ \t]*)<details open>[ \t]*$",
        r'\1<details class="feed" open>',
        text,
    )
    text = wrap_tables(text)
    text = add_header_attributes(text)
    text = escape_broken_markup(text)

    if '<body id="top">' not in text:
        text = text.replace("<body>", '<body id="top">', 1)

    return text


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT,
        help="directory containing the generated report pages",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write pages here instead of updating the source directory",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="report pages that would change without writing them",
    )
    args = parser.parse_args(argv[1:])

    config = load_config()
    output_dir = args.output or args.source
    if not args.check:
        output_dir.mkdir(parents=True, exist_ok=True)

    pages = sorted(args.source.glob("*.html"))
    if not pages:
        parser.error(f"no report pages found in {args.source}")

    changed = []
    for path in pages:
        rendered = build_page(path, config)
        target = output_dir / path.name
        previous = target.read_text(encoding="utf-8") if target.exists() else None
        if rendered != previous:
            changed.append(path.name)
            if not args.check:
                target.write_text(rendered, encoding="utf-8")
                print(f"updated {target}")
        elif not args.check:
            print(f"unchanged {target}")

    if args.check:
        if changed:
            print("out of date: " + ", ".join(changed), file=sys.stderr)
            return 1
        print("all report pages are up to date")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
