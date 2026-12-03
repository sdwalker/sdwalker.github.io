# uscan reports

Static reports comparing package versions in OpenWrt and related trees with
their upstream releases. Each row is enriched with maintenance status, known
CVEs and `uscan` watch-file warnings.

## Screenshots

Feed counters default to **Not current** packages. The kebab menu beside the
feeds can also add **Indeterminable** and **No watch file** packages.

| Desktop, light | Desktop, dark |
| --- | --- |
| ![Report with feed counters in the light theme](screenshots/desktop-light.png) | ![Report with feed counters in the dark theme](screenshots/desktop-dark.png) |

| Counter options | Compact feed list |
| --- | --- |
| ![Counter menu with all three statuses selected](screenshots/counter-menu-desktop.png) | ![Short feed list with the counter menu at the right](screenshots/short-feed-nav.png) |

| Mobile, light | Mobile menu, dark |
| --- | --- |
| ![Mobile report layout in the light theme](screenshots/mobile-light.png) | ![Mobile counter menu in the dark theme](screenshots/mobile-menu-dark.png) |

## Structure

```
.
├── *.html            Generated report pages
├── css/uscan.css     Shared design system for every page
├── js/site.js        Shared progressive enhancements
├── icons/            Package, VCS and link icons
├── screenshots/      README previews of the report layout
├── favicon.svg       Site icon
└── tools/
    ├── build.py      Report shell generator
    ├── site.json     Page titles, descriptions and navigation
    └── requirements.txt
```

- **HTML pages** contain the report data produced by `uscan` and
  `search_vulns`, wrapped in the shared shell by `tools/build.py`. Update the
  generator rather than hand-editing the shell or table rows.
- **`css/uscan.css`** owns all presentation, including light/dark themes,
  responsive tables, sorting affordances and print styles.
- **`js/site.js`** is the only JavaScript needed by the report pages. It adds
  sortable column headings, live package counters on the feed links and opens a
  collapsed feed when a deep link points into it.
- **`icons/`** contains the 16px PNGs referenced by the generated rows.
- **`screenshots/`** holds the preview images used in this README.
- **`tools/`** rebuilds the HTML shell around fresh report data.

## Regenerating the pages

`uscan` and `search_vulns` write the package tables. After they have produced
or updated the report pages, run:

```sh
python3 -m pip install -r tools/requirements.txt
python3 tools/build.py
python3 tools/build.py --check
```

`build.py`:

- accepts either the original `uscan` output or pages it has already built;
- preserves the package rows, CVEs, warnings and timestamps;
- is idempotent, so running it twice changes nothing;
- escapes malformed values such as `<name@example.com>` and `<none>` that the
  report generator can emit as if they were HTML tags;
- exits non-zero from `--check` if a page is out of date.

Use `--source DIR --output DIR` to build into a separate directory. Add new
report files to `tools/site.json` so their heading, description and project
navigation are correct.

The generator owns the document head, header, project and feed navigation,
page intro, table wrappers, column affordances and footer. The report data
inside the tables remains the responsibility of `uscan` and `search_vulns`.

## Conventions

- Pages have one `<h1>`, a `<header>`, `<nav>` landmarks, a `<main>` and a
  `<footer>`. The project switcher exposes recent releases directly and older
  reports through the **All versions** disclosure.
- Tables are wrapped in `.table-wrap` for horizontal scrolling. Headers use
  `scope="col"` and are linked back to their feed heading with
  `aria-labelledby`.
- The first column is a status indicator. Status is conveyed by a symbol,
  a text legend and colour, so it does not rely on colour alone.
- Tables are already in package-name order in the generated HTML. JavaScript is
  not required to read, search or print a page; sorting is an enhancement.
- Sorting ignores the tickets and patchwork columns, treats versions
  numerically (`1.2.10` after `1.2.9`), and keeps empty cells at the bottom.
- Feed links show a live count of packages matching the selected statuses. The
  count defaults to **Not current**; the menu beside the feeds can add
  indeterminable and no-watch-file packages. Selections are per visit and are
  deliberately not stored.

## Local preview

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000/>.
