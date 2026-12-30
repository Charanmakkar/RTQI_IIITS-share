// RTQI_IIITS Master Hub & Web Docs JS (Zero dependencies · Offline-safe)
document.addEventListener("DOMContentLoaded", () => {
  // 1. Mobile sidebar drawer with backdrop & aria-expanded
  const menuBtn = document.querySelector(".menu-btn");
  const sidebar = document.querySelector(".sidebar");
  let backdrop = document.querySelector(".sidebar-backdrop");
  if (sidebar && !backdrop) {
    backdrop = document.createElement("div");
    backdrop.className = "sidebar-backdrop";
    document.body.appendChild(backdrop);
  }
  const setDrawer = (open) => {
    if (!sidebar) return;
    sidebar.classList.toggle("open", open);
    if (backdrop) backdrop.classList.toggle("open", open);
    if (menuBtn) menuBtn.setAttribute("aria-expanded", String(open));
  };
  if (menuBtn && sidebar) {
    menuBtn.setAttribute("aria-expanded", "false");
    menuBtn.addEventListener("click", () => setDrawer(!sidebar.classList.contains("open")));
    if (backdrop) backdrop.addEventListener("click", () => setDrawer(false));
    document.querySelectorAll(".nav a").forEach((a) =>
      a.addEventListener("click", () => setDrawer(false))
    );
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && sidebar.classList.contains("open")) {
        setDrawer(false);
        menuBtn.focus();
      }
    });
  }

  // 2. Live search + category chips for Reports & Docs library
  const search = document.getElementById("doc-search");
  const filterItems = Array.from(document.querySelectorAll("[data-filter-item]"));
  if (search && filterItems.length) {
    const filterBar = document.querySelector("[data-doc-filter-bar]");
    const countNote = document.querySelector("[data-doc-filter-count]");
    let activeCat = "all";

    const applyLibraryFilter = () => {
      const q = search.value.trim().toLowerCase();
      let shown = 0;
      filterItems.forEach((el) => {
        const cat = el.getAttribute("data-category") || "";
        const matchCat = activeCat === "all" || cat === activeCat;
        const matchQ = !q || el.textContent.toLowerCase().includes(q);
        const show = matchCat && matchQ;
        el.style.display = show ? "" : "none";
        if (show) shown++;
      });
      // Hide empty section cards when filtering
      document.querySelectorAll("[data-filter-group]").forEach((card) => {
        const anyVisible = Array.from(card.querySelectorAll("[data-filter-item]")).some(
          (el) => el.style.display !== "none"
        );
        card.style.display = anyVisible ? "" : "none";
      });
      if (countNote) {
        countNote.textContent = `Showing ${shown} of ${filterItems.length} resources`;
      }
    };

    search.addEventListener("input", applyLibraryFilter);
    if (filterBar) {
      filterBar.querySelectorAll(".filter-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          activeCat = chip.getAttribute("data-cat") || "all";
          filterBar.querySelectorAll(".filter-chip").forEach((c) => c.classList.toggle("active", c === chip));
          applyLibraryFilter();
        });
      });
    }
    applyLibraryFilter();
  }

  // 3. Live filter for data tables (CSV / BOM / CPL / Sheets)
  document.querySelectorAll("[data-table-search]").forEach((input) => {
    // Skip tables already managed by portal-core.js status-chip + search filtering
    if (input.dataset.rtqiFilterBound === "1") return;
    const targetSel = input.getAttribute("data-table-search");
    const table = document.querySelector(targetSel);
    const counter = document.querySelector(`[data-count-for="${targetSel}"]`);
    if (!table) return;
    const rows = Array.from(table.querySelectorAll("tbody tr"));
    const updateCount = (shown) => {
      if (counter) counter.textContent = `Showing ${shown} of ${rows.length} rows`;
    };
    updateCount(rows.length);
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      let shown = 0;
      rows.forEach((tr) => {
        const match = !q || tr.textContent.toLowerCase().includes(q);
        tr.style.display = match ? "" : "none";
        if (match) shown++;
      });
      updateCount(shown);
    });
  });

  // 4. Workbook sheet tab switching + ARIA state
  const sheetTabs = document.querySelectorAll("[data-sheet-tab]");
  const sheetSections = document.querySelectorAll(".sheet-section");
  if (sheetTabs.length && sheetSections.length) {
    const activate = (id) => {
      sheetTabs.forEach((t) => {
        const active = t.getAttribute("data-sheet-tab") === id;
        t.classList.toggle("active", active);
        t.setAttribute("aria-pressed", String(active));
      });
      sheetSections.forEach((s) => {
        s.classList.toggle("hidden-sheet", id !== "all" && s.id !== id);
      });
    };
    sheetTabs.forEach((tab) => {
      tab.setAttribute("aria-pressed", String(tab.classList.contains("active")));
      tab.addEventListener("click", (e) => {
        e.preventDefault();
        const id = tab.getAttribute("data-sheet-tab");
        activate(id);
        if (id !== "all") {
          const el = document.getElementById(id);
          if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });
    document.querySelectorAll('a[href^="#sheet-"]').forEach((a) => {
      a.addEventListener("click", (e) => {
        const id = a.getAttribute("href").slice(1);
        const target = document.getElementById(id);
        if (target && target.classList.contains("sheet-section")) {
          e.preventDefault();
          activate(id);
          target.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });
    if (location.hash && document.getElementById(location.hash.slice(1))) {
      const id = location.hash.slice(1);
      if (document.getElementById(id).classList.contains("sheet-section")) {
        activate(id);
      }
    }
  }

  // 5. Auto-generated collapsible "On This Page" TOC for long doc pages
  const docBody = document.querySelector(".doc-body");
  if (docBody) {
    const headings = Array.from(docBody.querySelectorAll("h2[id], h1[id]")).filter(
      (h) => h.textContent.trim().length > 0
    );
    if (headings.length >= 4 && !document.querySelector("details.doc-toc")) {
      const toc = document.createElement("details");
      toc.className = "doc-toc";
      if (headings.length <= 10) toc.setAttribute("open", "");
      const links = headings
        .map((h) => `<li><a href="#${h.id}">${h.textContent.trim()}</a></li>`)
        .join("");
      toc.innerHTML = `<summary>On This Page (${headings.length} sections)</summary><ul class="doc-toc-list">${links}</ul>`;
      docBody.parentNode.insertBefore(toc, docBody);
    }
  }

  // 6. Copy buttons for code/config/JSON/DTS/YAML/Python viewers
  document.querySelectorAll("[data-copy-target]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const el = document.querySelector(btn.getAttribute("data-copy-target"));
      if (!el) return;
      if (window.RTQI_COPY_TEXT) {
        window.RTQI_COPY_TEXT(el.textContent, btn);
      }
    });
  });
});
