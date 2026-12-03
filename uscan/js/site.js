/* Progressive enhancements for the generated uscan pages.
 *
 * The document is complete and readable without JavaScript. This script only:
 *   1. turns table headings into buttons that sort their table,
 *   2. adds live package counters to feed links, and
 *   3. opens a collapsed feed when a deep link points inside it.
 */

"use strict";

(() => {
  const collator = new Intl.Collator(undefined, {
    numeric: true,
    sensitivity: "base",
  });

  // Keep the familiar status order when the first column is sorted.
  const STATUS_RANK = new Map([
    ["current", 0],
    ["notCurrent", 1],
    ["indeterminable", 2],
    ["noWatchFile", 3],
    ["variable", 4],
    ["notApplicable", 5],
  ]);

  const keyCache = new WeakMap();

  function cellText(cell) {
    const text = cell.textContent.replace(/\s+/g, " ").trim();
    const alternatives = [...cell.querySelectorAll("img[alt]")]
      .map((image) => image.alt)
      .filter(Boolean);
    return alternatives.length ? `${alternatives.join(" ")} ${text}`.trim() : text;
  }

  function keyFor(row, cell, heading) {
    if (heading.dataset.sort === "status") {
      for (const [name, rank] of STATUS_RANK) {
        if (row.classList.contains(name)) return { value: rank, empty: false };
      }
      return { value: STATUS_RANK.size, empty: false };
    }

    const value = cellText(cell);
    return { value, empty: value === "" };
  }

  function keysFor(table, column) {
    let columns = keyCache.get(table);
    if (!columns) {
      columns = new Map();
      keyCache.set(table, columns);
    }

    let keys = columns.get(column);
    if (!keys) {
      keys = new WeakMap();
      columns.set(column, keys);
    }
    return keys;
  }

  function compare(a, b, direction) {
    if (a.empty || b.empty) {
      if (a.empty && b.empty) return 0;
      return a.empty ? 1 : -1; // Empty cells always sink to the bottom.
    }

    let result;
    if (typeof a.value === "number" && typeof b.value === "number") {
      result = a.value - b.value;
    } else {
      result = collator.compare(String(a.value), String(b.value));
    }
    return direction === "ascending" ? result : -result;
  }

  function sortTable(table, heading, headings) {
    const body = table.tBodies[0];
    if (!body) return;

    const column = heading.cellIndex;
    const current = heading.getAttribute("aria-sort");
    const direction = current === "ascending" ? "descending" : "ascending";
    const cache = keysFor(table, column);

    const items = [...body.rows].map((row) => {
      let key = cache.get(row);
      if (!key) {
        key = keyFor(row, row.cells[column], heading);
        cache.set(row, key);
      }
      return { row, key };
    });

    items.sort((a, b) => compare(a.key, b.key, direction));

    const fragment = document.createDocumentFragment();
    for (const item of items) fragment.append(item.row);
    body.append(fragment);

    for (const other of headings) {
      if (other !== heading) other.removeAttribute("aria-sort");
    }
    heading.setAttribute("aria-sort", direction);
  }

  function enableSorting(table) {
    const headingRow = table.tHead && table.tHead.rows[0];
    const body = table.tBodies[0];
    if (!headingRow || !body || body.rows.length < 2) return;

    const headings = [...headingRow.cells].filter(
      (heading) => heading.dataset.sort !== "none"
    );

    for (const heading of headings) {
      const label = heading.getAttribute("title") || heading.textContent.trim();
      const button = document.createElement("button");
      button.type = "button";
      button.className = "sort-button";
      button.setAttribute("aria-label", `Sort by ${label}`);

      while (heading.firstChild) button.append(heading.firstChild);
      heading.append(button);
      button.addEventListener("click", () =>
        sortTable(table, heading, headings)
      );
    }
  }

  const COUNTER_TYPES = [
    { value: "notCurrent", label: "not current" },
    { value: "indeterminable", label: "indeterminable" },
    { value: "noWatchFile", label: "no watch file" },
  ];

  function initFeedCounters() {
    const menus = [...document.querySelectorAll(".nav-kebab")];
    const links = [...document.querySelectorAll(".feed-nav a[href^='#']")];
    if (!menus.length || !links.length) return;

    for (const menu of menus) menu.hidden = false;

    const rowsByLink = new Map();
    for (const link of links) {
      let id;
      try {
        id = decodeURIComponent(link.hash.slice(1));
      } catch {
        id = link.hash.slice(1);
      }

      const target = document.getElementById(id);
      const feed = target && target.closest("details");
      const table = feed && feed.querySelector("table");
      rowsByLink.set(
        link,
        table && table.tBodies[0] ? [...table.tBodies[0].rows] : []
      );
    }

    const inputs = [
      ...document.querySelectorAll(".nav-kebab input[data-counter-type]"),
    ];
    const entries = new Map();

    function describe(count, labels) {
      const noun = count === 1 ? "package" : "packages";
      return `${count} ${noun} matching ${labels.join(", ")}`;
    }

    function update() {
      const types = inputs
        .filter((input) => input.checked)
        .map((input) => input.dataset.counterType);
      const labels = COUNTER_TYPES.filter((type) =>
        types.includes(type.value)
      ).map((type) => type.label);

      for (const link of links) {
        let entry = entries.get(link);
        if (!entry) {
          const badge = document.createElement("span");
          badge.className = "nav-count";
          badge.setAttribute("aria-hidden", "true");

          const description = document.createElement("span");
          description.className = "visually-hidden nav-count__label";

          link.append(badge, description);
          entry = { badge, description };
          entries.set(link, entry);
        }

        if (!types.length) {
          entry.badge.hidden = true;
          entry.badge.textContent = "";
          entry.description.textContent = "";
          continue;
        }

        const rows = rowsByLink.get(link) || [];
        const count = rows.filter((row) =>
          types.some((type) => row.classList.contains(type))
        ).length;
        const text = describe(count, labels);

        entry.badge.hidden = false;
        entry.badge.textContent = String(count);
        entry.badge.classList.toggle("is-zero", count === 0);
        entry.badge.title = text;
        entry.description.textContent = text;
      }
    }

    inputs.forEach((input) => input.addEventListener("change", update));
    update();

    for (const menu of menus) {
      const details = menu.querySelector("details");
      if (!details) continue;

      document.addEventListener("click", (event) => {
        if (details.open && !menu.contains(event.target)) details.open = false;
      });

      document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !details.open) return;
        details.open = false;
        const summary = details.querySelector("summary");
        if (summary) summary.focus();
      });
    }
  }

  function revealDeepLink() {
    let id;
    try {
      id = decodeURIComponent(window.location.hash.slice(1));
    } catch {
      return; // Ignore malformed percent-encoding in the URL.
    }
    if (!id) return;

    const target = document.getElementById(id);
    const feed = target && target.closest("details");
    if (feed && !feed.open) {
      feed.open = true;
      requestAnimationFrame(() => target.scrollIntoView({ block: "start" }));
    }
  }

  function init() {
    document.querySelectorAll("table[id$='Table']").forEach(enableSorting);
    initFeedCounters();
    revealDeepLink();
    window.addEventListener("hashchange", revealDeepLink);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();
