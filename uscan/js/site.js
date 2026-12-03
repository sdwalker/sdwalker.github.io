/* Progressive enhancements for the generated uscan pages.
 *
 * The document is complete and readable without JavaScript. This script only:
 *   1. turns table headings into buttons that sort their table, and
 *   2. opens a collapsed feed when a deep link points inside it.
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
    revealDeepLink();
    window.addEventListener("hashchange", revealDeepLink);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();
