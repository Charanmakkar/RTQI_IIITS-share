/* =====================================================================
   RTQI_IIITS Shared Portal Core (Zero dependencies · Offline-safe)
   Syncs theme, global Ctrl+K search, lightbox, back-to-top, and
   accessible table enhancements across Hub, Docs, HW Portal & SW Portal.
   ===================================================================== */
(function () {
  "use strict";

  const ICON_SUN = '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const ICON_MOON = '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>';
  const ICON_SEARCH = '<svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>';
  const ICON_UP = '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m18 15-6-6-6 6"/></svg>';

  function getRootPrefix() {
    const script = document.querySelector('script[src*="portal-core.js"]');
    if (script) {
      const src = script.getAttribute("src") || "";
      const idx = src.indexOf("assets/js/portal-core.js");
      if (idx !== -1) return src.slice(0, idx);
    }
    return window.RTQI_ROOT || "";
  }

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (ch) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]
    ));
  }

  /* -------------------------------------------------------------------
     1. Synchronized Light / Dark Theme
     ------------------------------------------------------------------- */
  function isDark() {
    return document.documentElement.getAttribute("data-theme") === "dark";
  }

  function updateThemeButtons() {
    const dark = isDark();
    document.querySelectorAll("[data-theme-toggle], #theme-toggle, #themeToggle").forEach((btn) => {
      btn.setAttribute("aria-pressed", String(dark));
      btn.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
      const iconOnly = btn.hasAttribute("data-icon-only");
      if (iconOnly) {
        btn.innerHTML = dark ? ICON_SUN : ICON_MOON;
      } else {
        btn.innerHTML = `${dark ? ICON_SUN : ICON_MOON}<span>${dark ? "Light Mode" : "Dark Mode"}</span>`;
      }
    });
  }

  function setTheme(nextDark) {
    if (nextDark) {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    try {
      localStorage.setItem("rtqi-theme", nextDark ? "dark" : "light");
    } catch {}
    updateThemeButtons();
  }

  function initTheme() {
    updateThemeButtons();
    document.querySelectorAll("[data-theme-toggle], #theme-toggle, #themeToggle").forEach((btn) => {
      if (btn.dataset.rtqiThemeBound) return;
      btn.dataset.rtqiThemeBound = "1";
      btn.addEventListener("click", () => setTheme(!isDark()));
    });
    window.addEventListener("storage", (e) => {
      if (e.key === "rtqi-theme") setTheme(e.newValue === "dark");
    });
  }

  /* -------------------------------------------------------------------
     2. Unified Global Search Modal (Ctrl+K across ALL 81 pages)
     ------------------------------------------------------------------- */
  function initGlobalSearch() {
    // Remove legacy HW modal if present so only one unified modal handles Ctrl+K
    const legacyModal = document.getElementById("search-modal");
    if (legacyModal) legacyModal.remove();

    const rootPrefix = getRootPrefix();
    let lastFocus = null;
    let activeCategory = "all";
    let selectedIndex = -1;

    const modal = document.createElement("div");
    modal.className = "rtqi-search-modal";
    modal.id = "rtqi-search-modal";
    modal.setAttribute("role", "dialog");
    modal.setAttribute("aria-modal", "true");
    modal.setAttribute("aria-label", "Search RTQI_IIITS documentation");
    modal.innerHTML = `
      <div class="rtqi-search-dialog">
        <div class="rtqi-search-header">
          ${ICON_SEARCH}
          <input id="rtqi-search-input" type="search" autocomplete="off" aria-label="Search all pages and sections" placeholder="Search all 81 pages, V4, V3, BOM, DRC, YOLO11n, budget...">
          <button type="button" class="rtqi-search-close" id="rtqi-search-close" aria-label="Close search">Esc</button>
        </div>
        <div class="rtqi-search-filters" role="group" aria-label="Filter results by portal section">
          <button type="button" class="rtqi-search-chip active" data-cat="all">All</button>
          <button type="button" class="rtqi-search-chip" data-cat="Hub">Hub</button>
          <button type="button" class="rtqi-search-chip" data-cat="Docs">Web Docs</button>
          <button type="button" class="rtqi-search-chip" data-cat="HW Portal">HW Portal</button>
          <button type="button" class="rtqi-search-chip" data-cat="SW Portal">SW Portal</button>
          <button type="button" class="rtqi-search-chip" data-cat="3D Viewer">3D Viewers</button>
        </div>
        <div class="rtqi-search-results" id="rtqi-search-results" role="listbox" aria-label="Search results"></div>
        <div class="rtqi-search-footer">
          <span>↑↓ Navigate · Enter Open · Esc Close</span>
          <span id="rtqi-search-count"></span>
        </div>
      </div>
    `;
    document.body.appendChild(modal);

    const input = modal.querySelector("#rtqi-search-input");
    const resultsBox = modal.querySelector("#rtqi-search-results");
    const countEl = modal.querySelector("#rtqi-search-count");
    const closeBtn = modal.querySelector("#rtqi-search-close");
    const chips = Array.from(modal.querySelectorAll(".rtqi-search-chip"));

    const CAT_PILL = {
      "Hub": "pill-teal",
      "Docs": "pill-blue",
      "HW Portal": "pill-green",
      "SW Portal": "pill-purple",
      "3D Viewer": "pill-amber",
    };

    function getItems() {
      return Array.isArray(window.RTQI_MASTER_SEARCH_INDEX)
        ? window.RTQI_MASTER_SEARCH_INDEX
        : Array.isArray(window.RTQI_SEARCH_INDEX)
          ? window.RTQI_SEARCH_INDEX.map((x) => ({ ...x, category: "HW Portal" }))
          : [];
    }

    function render(query) {
      const q = (query || "").trim().toLowerCase();
      const tokens = q ? q.split(/\s+/).filter(Boolean) : [];
      const items = getItems();
      const matches = items.filter((item) => {
        if (activeCategory !== "all" && item.category !== activeCategory) return false;
        if (!tokens.length) return item.kind === "page";
        const hay = `${item.title} ${item.pageTitle || ""} ${item.category || ""} ${item.keywords || ""}`.toLowerCase();
        return tokens.every((t) => hay.includes(t));
      });
      const shown = matches.slice(0, 35);
      countEl.textContent = q
        ? `${matches.length} match${matches.length === 1 ? "" : "es"}`
        : `${shown.length} of ${items.filter((i) => i.kind === "page").length} pages`;
      selectedIndex = shown.length ? 0 : -1;

      if (!shown.length) {
        resultsBox.innerHTML = '<div class="rtqi-search-empty">No matching pages or sections found. Try a broader term or switch category.</div>';
        return;
      }

      resultsBox.innerHTML = shown.map((m, i) => {
        const cat = m.category || "Docs";
        const pillCls = CAT_PILL[cat] || "pill-slate";
        const href = m.url.startsWith("http") ? m.url : `${rootPrefix}${m.url}`;
        const meta = m.pageTitle && m.pageTitle !== m.title ? m.pageTitle : (m.kind === "section" ? "Section" : "Page");
        return `<a class="rtqi-search-item${i === 0 ? " active-result" : ""}" role="option" aria-selected="${i === 0}" href="${escapeHtml(href)}">
          <div class="rtqi-search-item-main">
            <div class="rtqi-search-item-title">${escapeHtml(m.title)}</div>
            <div class="rtqi-search-item-meta">${escapeHtml(meta)}</div>
          </div>
          <span class="pill ${pillCls}">${escapeHtml(cat)}</span>
        </a>`;
      }).join("");
    }

    function updateHighlight(nextIdx) {
      const links = Array.from(resultsBox.querySelectorAll(".rtqi-search-item"));
      if (!links.length) return;
      selectedIndex = (nextIdx + links.length) % links.length;
      links.forEach((el, i) => {
        const active = i === selectedIndex;
        el.classList.toggle("active-result", active);
        el.setAttribute("aria-selected", String(active));
        if (active) el.scrollIntoView({ block: "nearest" });
      });
    }

    function openSearch() {
      lastFocus = document.activeElement;
      modal.classList.add("open");
      input.value = "";
      render("");
      setTimeout(() => input.focus(), 10);
    }

    function closeSearch() {
      if (!modal.classList.contains("open")) return;
      modal.classList.remove("open");
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    }

    document.querySelectorAll("[data-search-trigger], #search-trigger").forEach((btn) => {
      btn.addEventListener("click", openSearch);
    });
    closeBtn.addEventListener("click", closeSearch);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeSearch();
    });
    input.addEventListener("input", () => render(input.value));
    resultsBox.addEventListener("click", (e) => {
      if (e.target.closest("a.rtqi-search-item")) closeSearch();
    });
    chips.forEach((chip) => {
      chip.addEventListener("click", () => {
        activeCategory = chip.getAttribute("data-cat") || "all";
        chips.forEach((c) => c.classList.toggle("active", c === chip));
        render(input.value);
        input.focus();
      });
    });

    document.addEventListener("keydown", (e) => {
      const inField = /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "");
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearch();
        return;
      }
      if (!modal.classList.contains("open")) {
        if (e.key === "/" && !inField && !e.ctrlKey && !e.metaKey && !e.altKey) {
          e.preventDefault();
          openSearch();
        }
        return;
      }
      if (e.key === "Escape") {
        e.preventDefault();
        closeSearch();
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        updateHighlight(selectedIndex + 1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        updateHighlight(selectedIndex - 1);
      } else if (e.key === "Enter") {
        const active = resultsBox.querySelector(".rtqi-search-item.active-result");
        if (active) {
          e.preventDefault();
          active.click();
        }
      }
    });

    window.RTQI_OPEN_SEARCH = openSearch;
  }

  /* -------------------------------------------------------------------
     3. Unified Image Lightbox (works across ALL pages)
     ------------------------------------------------------------------- */
  function initLightbox() {
    const legacy = document.getElementById("lightbox");
    if (legacy) legacy.remove();

    const box = document.createElement("div");
    box.className = "rtqi-lightbox";
    box.id = "rtqi-lightbox";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", "Expanded image preview");
    box.innerHTML = `
      <button type="button" class="rtqi-lightbox-close" aria-label="Close image preview">&times;</button>
      <img src="" alt="">
      <div class="rtqi-lightbox-cap"></div>
    `;
    document.body.appendChild(box);

    const imgEl = box.querySelector("img");
    const capEl = box.querySelector(".rtqi-lightbox-cap");
    const closeBtn = box.querySelector(".rtqi-lightbox-close");
    let lastFocus = null;

    function close() {
      if (!box.classList.contains("open")) return;
      box.classList.remove("open");
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    }

    function open(src, alt) {
      lastFocus = document.activeElement;
      imgEl.src = src;
      imgEl.alt = alt || "Expanded preview";
      capEl.textContent = alt || "";
      box.classList.add("open");
      closeBtn.focus();
    }

    const targets = document.querySelectorAll(
      ".img-card img, .hero-visual img, .hero img, .docx-img, .doc-main img, .diagram-card img, .preview-img, .figure-embed img, .hardware-img"
    );
    targets.forEach((img) => {
      if (img.closest("a")) return; // keep clickable showcase links navigating normally
      img.setAttribute("tabindex", "0");
      img.setAttribute("role", "button");
      const label = img.alt ? `Zoom image: ${img.alt}` : "Zoom image";
      img.setAttribute("aria-label", label);
      img.addEventListener("click", () => open(img.src, img.alt));
      img.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          open(img.src, img.alt);
        }
      });
    });

    closeBtn.addEventListener("click", close);
    box.addEventListener("click", (e) => {
      if (e.target === box) close();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") close();
    });
  }

  /* -------------------------------------------------------------------
     4. Back-to-Top Button
     ------------------------------------------------------------------- */
  function initBackToTop() {
    document.querySelectorAll(".back-to-top").forEach((el) => el.remove());
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "rtqi-back-top";
    btn.setAttribute("aria-label", "Back to top");
    btn.innerHTML = `${ICON_UP}<span>Top</span>`;
    btn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    document.body.appendChild(btn);
    window.addEventListener("scroll", () => {
      btn.classList.toggle("show", window.scrollY > 360);
    }, { passive: true });
  }

  /* -------------------------------------------------------------------
     5. Semantic Status Pills, Row Tinting, Accessible Table Regions & Sort
     ------------------------------------------------------------------- */
  function classifyStatus(raw) {
    const t = raw.trim();
    const u = t.toUpperCase();
    if (!t || t.length > 44) return null;
    if (/^(PASS|PASSED|OK|ACTIVE|APPROVED|COMPLETE|DONE|VERIFIED|CONFIRMED|TESTED)$/.test(u)) {
      return { cls: "pill-green", row: null, bucket: "PASS" };
    }
    if (/^POPULATE$|^ASSEMBLED$|^IN SCOPE$/.test(u)) {
      return { cls: "pill-teal", row: null, bucket: "POPULATE" };
    }
    if (/^DNP\b|^OMITTED\b/.test(u)) {
      return { cls: "pill-amber", row: "row-dnp", bucket: "DNP" };
    }
    if (/^NEW\b/.test(u)) {
      return { cls: "pill-purple", row: "row-new", bucket: "NEW" };
    }
    if (/^CHANGED\b|^UPGRADED\b/.test(u)) {
      return { cls: "pill-blue", row: "row-changed", bucket: "CHANGED" };
    }
    if (/^RPI5 STACKING HDR$/.test(u)) {
      return { cls: "pill-blue", row: "row-changed", bucket: "SPECIAL" };
    }
    if (/^WARN(ING)?\b|^PROBABLE\b|^MEDIUM\b|^MED[–-]HIGH\b|^IN PROGRESS\b|^PARTIAL\b/.test(u)) {
      return { cls: "pill-amber", row: "row-warn", bucket: "WARN" };
    }
    if (/^FAIL(ED)?\b|^BLOCKED\b|^HIGH\b|^HIGH RISK\b|^MISSING\b|^CRITICAL\b|^EOL\b/.test(u)) {
      return { cls: "pill-red", row: "row-fail", bucket: "FAIL" };
    }
    if (/^UNVERIFIED\b|^NOT EXECUTED\b|^SKIPPED\b|^TBD\b/.test(u)) {
      return { cls: "pill-amber", row: null, bucket: "PENDING" };
    }
    if (/^LOW\b|^NOT STARTED\b|^FUTURE\b|^OPTIONAL\b/.test(u)) {
      return { cls: "pill-slate", row: null, bucket: "INFO" };
    }
    return null;
  }

  function enhanceTables() {
    document.querySelectorAll(".table-wrap").forEach((wrap, idx) => {
      wrap.setAttribute("role", "region");
      wrap.setAttribute("tabindex", "0");
      if (!wrap.getAttribute("aria-label")) {
        const heading = wrap.closest(".card, .sheet-section, section, .wb-panel")?.querySelector("h2, h3");
        wrap.setAttribute("aria-label", heading ? `${heading.textContent.trim()} table` : `Data table ${idx + 1}`);
      }
    });

    document.querySelectorAll("table").forEach((table) => {
      const thead = table.querySelector("thead");
      const tbody = table.querySelector("tbody");
      if (!thead || !tbody) return;

      const headerRow = thead.querySelector("tr");
      if (!headerRow) return;
      const ths = Array.from(headerRow.querySelectorAll("th"));
      ths.forEach((th) => th.setAttribute("scope", "col"));

      // Identify status-like columns
      const statusCols = [];
      ths.forEach((th, i) => {
        const h = th.textContent.trim().toLowerCase();
        if (/(^|\s)(status|populate|assembly state|verification|readiness|result|state|severity|likelihood|verdict)(\s|$|\/)/.test(h)) {
          statusCols.push(i);
        }
      });

      const rows = Array.from(tbody.querySelectorAll("tr"));
      if (statusCols.length && rows.length <= 600) {
        const bucketCounts = {};
        rows.forEach((tr) => {
          const cells = tr.querySelectorAll("td");
          statusCols.forEach((ci) => {
            const td = cells[ci];
            if (!td || td.querySelector(".pill, .status-pill, a, button, code")) return;
            const info = classifyStatus(td.textContent);
            if (!info) return;
            const raw = td.textContent.trim();
            td.innerHTML = `<span class="status-pill ${info.cls}">${escapeHtml(raw)}</span>`;
            if (info.row && !tr.classList.contains("total-row")) tr.classList.add(info.row);
            tr.dataset.statusBucket = tr.dataset.statusBucket || info.bucket;
            bucketCounts[info.bucket] = (bucketCounts[info.bucket] || 0) + 1;
          });
        });

        // Add interactive quick-filter chips for BOM / status tables with >= 10 rows and >= 2 buckets
        const buckets = Object.keys(bucketCounts);
        if (rows.length >= 10 && buckets.length >= 2 && table.id && !table.classList.contains("sheet-table")) {
          const searchInput = document.querySelector(`[data-table-search="#${table.id}"]`);
          const wrap = table.closest(".table-wrap");
          const bar = document.createElement("div");
          bar.className = "filter-bar";
          bar.setAttribute("role", "group");
          bar.setAttribute("aria-label", "Filter rows by status");
          const allBtn = `<button type="button" class="filter-chip active" data-b="ALL">All (${rows.length})</button>`;
          const btns = buckets.map((b) => `<button type="button" class="filter-chip" data-b="${b}">${b} (${bucketCounts[b]})</button>`).join("");
          bar.innerHTML = allBtn + btns;
          const anchor = wrap;
          if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(bar, anchor);

          let activeBucket = "ALL";
          const counter = document.querySelector(`[data-count-for="#${table.id}"]`);
          const applyFilters = () => {
            const q = searchInput ? searchInput.value.trim().toLowerCase() : "";
            let shown = 0;
            rows.forEach((tr) => {
              const matchB = activeBucket === "ALL" || tr.dataset.statusBucket === activeBucket;
              const matchQ = !q || tr.textContent.toLowerCase().includes(q);
              const show = matchB && matchQ;
              tr.style.display = show ? "" : "none";
              if (show) shown++;
            });
            if (counter) counter.textContent = `Showing ${shown} of ${rows.length} rows`;
          };
          bar.querySelectorAll(".filter-chip").forEach((chip) => {
            chip.addEventListener("click", () => {
              activeBucket = chip.getAttribute("data-b") || "ALL";
              bar.querySelectorAll(".filter-chip").forEach((c) => c.classList.toggle("active", c === chip));
              applyFilters();
            });
          });
          if (searchInput) {
            searchInput.dataset.rtqiFilterBound = "1";
            searchInput.addEventListener("input", applyFilters);
          }
          applyFilters();
        }
      }

      // Click-to-sort on flat uniform tables (skip merged/formula/total tables)
      const hasMerged = table.querySelector("td[colspan], th[colspan], td[rowspan], tr.total-row, tr.title-row, tr.section-row, td[data-formula]");
      if (!hasMerged && !table.classList.contains("sheet-table") && rows.length >= 4 && rows.length <= 500 && ths.length >= 2) {
        ths.forEach((th, colIdx) => {
          if (!th.textContent.trim()) return;
          th.classList.add("sortable");
          th.setAttribute("tabindex", "0");
          th.setAttribute("aria-sort", "none");
          const doSort = () => {
            const cur = th.getAttribute("aria-sort");
            const asc = cur !== "ascending";
            ths.forEach((other) => other.setAttribute("aria-sort", "none"));
            th.setAttribute("aria-sort", asc ? "ascending" : "descending");
            const currentRows = Array.from(tbody.querySelectorAll("tr"));
            const numRe = /^[₹$€,\s+-]*\d+(?:\.\d+)?$/;
            currentRows.sort((a, b) => {
              const av = (a.children[colIdx]?.textContent || "").trim();
              const bv = (b.children[colIdx]?.textContent || "").trim();
              if (numRe.test(av) && numRe.test(bv)) {
                const an = parseFloat(av.replace(/[₹$€,\s]/g, ""));
                const bn = parseFloat(bv.replace(/[₹$€,\s]/g, ""));
                return asc ? an - bn : bn - an;
              }
              return asc
                ? av.localeCompare(bv, undefined, { numeric: true, sensitivity: "base" })
                : bv.localeCompare(av, undefined, { numeric: true, sensitivity: "base" });
            });
            currentRows.forEach((r) => tbody.appendChild(r));
          };
          th.addEventListener("click", doSort);
          th.addEventListener("keydown", (e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              doSort();
            }
          });
        });
      }
    });
  }

  /* -------------------------------------------------------------------
     6. Copy-to-Clipboard Utility
     ------------------------------------------------------------------- */
  window.RTQI_COPY_TEXT = async function (text, btn) {
    const orig = btn.textContent;
    let ok = false;
    try {
      await navigator.clipboard.writeText(text);
      ok = true;
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { ok = document.execCommand("copy"); } catch {}
      document.body.removeChild(ta);
    }
    btn.textContent = ok ? "Copied!" : "Failed";
    setTimeout(() => { btn.textContent = orig; }, 1600);
  };

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initGlobalSearch();
    initLightbox();
    initBackToTop();
    enhanceTables();
  });
})();
