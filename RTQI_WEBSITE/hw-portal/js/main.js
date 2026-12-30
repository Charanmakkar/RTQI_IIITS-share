/* =====================================================================
   RTQI HW Engineering Portal — Interactive Scripts
   Works alongside ../../assets/js/portal-core.js (theme, Ctrl+K, lightbox)
   ===================================================================== */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", () => {
    // 1. Mobile nav toggle
    const menuToggle = document.getElementById("menu-toggle");
    const navLinks = document.getElementById("nav-links");
    if (menuToggle && navLinks) {
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-controls", "nav-links");
      menuToggle.addEventListener("click", () => {
        const open = navLinks.classList.toggle("open");
        menuToggle.setAttribute("aria-expanded", String(open));
      });
    }

    // 2. Keyboard & touch accessible dropdown menus
    const dropdownItems = Array.from(document.querySelectorAll(".nav-item")).filter(
      (item) => item.querySelector(".nav-dropdown-btn")
    );
    const closeAllDropdowns = () => {
      dropdownItems.forEach((item) => {
        item.classList.remove("open");
        const btn = item.querySelector(".nav-dropdown-btn");
        if (btn) btn.setAttribute("aria-expanded", "false");
      });
    };
    dropdownItems.forEach((item) => {
      const btn = item.querySelector(".nav-dropdown-btn");
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-haspopup", "true");
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const willOpen = !item.classList.contains("open");
        closeAllDropdowns();
        if (willOpen) {
          item.classList.add("open");
          btn.setAttribute("aria-expanded", "true");
        }
      });
    });
    document.addEventListener("click", closeAllDropdowns);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeAllDropdowns();
    });

    // 3. Copy buttons for code blocks
    document.querySelectorAll("pre").forEach((pre) => {
      if (pre.parentElement && pre.parentElement.classList.contains("code-block-wrap")) return;
      const wrap = document.createElement("div");
      wrap.className = "code-block-wrap";
      pre.parentNode.insertBefore(wrap, pre);
      wrap.appendChild(pre);

      const btn = document.createElement("button");
      btn.className = "copy-btn";
      btn.type = "button";
      btn.textContent = "Copy";
      btn.addEventListener("click", () => {
        if (window.RTQI_COPY_TEXT) {
          window.RTQI_COPY_TEXT(pre.innerText, btn);
        } else {
          navigator.clipboard.writeText(pre.innerText).then(() => {
            btn.textContent = "Copied!";
            setTimeout(() => (btn.textContent = "Copy"), 1500);
          });
        }
      });
      wrap.appendChild(btn);
    });

    // 4. Workbook sheet tabs, cross-sheet jump links & row filter
    const wbTabs = document.querySelectorAll(".wb-tab");
    const wbPanels = document.querySelectorAll(".wb-panel");
    const wbSearch = document.getElementById("wb-search");
    const activateSheet = (targetId, scrollToTop) => {
      if (!targetId) return;
      wbTabs.forEach((t) => {
        const active = t.getAttribute("data-sheet") === targetId;
        t.classList.toggle("active", active);
        t.setAttribute("aria-pressed", String(active));
      });
      wbPanels.forEach((p) => p.classList.toggle("active", p.id === targetId));
      if (wbSearch) wbSearch.value = "";
      document.querySelectorAll(".wb-panel.active tbody tr").forEach((tr) => {
        tr.style.display = "";
      });
      if (scrollToTop) {
        const panel = document.getElementById(targetId);
        if (panel) panel.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    };
    if (wbTabs.length > 0) {
      wbTabs.forEach((tab) => {
        tab.setAttribute("aria-pressed", String(tab.classList.contains("active")));
        tab.addEventListener("click", () => activateSheet(tab.getAttribute("data-sheet"), false));
      });
      document.querySelectorAll("a.wb-jump[data-sheet-target]").forEach((a) => {
        a.addEventListener("click", (e) => {
          e.preventDefault();
          activateSheet(a.getAttribute("data-sheet-target"), true);
        });
      });
    }
    if (wbSearch) {
      wbSearch.setAttribute("aria-label", "Filter rows in active worksheet");
      wbSearch.addEventListener("input", () => {
        const q = wbSearch.value.trim().toLowerCase();
        const activePanel = document.querySelector(".wb-panel.active");
        if (!activePanel) return;
        activePanel.querySelectorAll("tbody tr").forEach((tr) => {
          tr.style.display = !q || tr.innerText.toLowerCase().includes(q) ? "" : "none";
        });
      });
    }

    // 4b. Universal table search (BOM, CPL & verification matrices)
    document.querySelectorAll("input[data-table-search]").forEach((input) => {
      if (input.dataset.rtqiFilterBound === "1") return;
      const sel = input.getAttribute("data-table-search");
      const table = sel ? document.querySelector(sel) : null;
      if (!table) return;
      const rows = Array.from(table.querySelectorAll("tbody tr"));
      const counter = document.querySelector(`[data-count-for="${sel}"]`);
      const apply = () => {
        const q = input.value.trim().toLowerCase();
        let shown = 0;
        rows.forEach((tr) => {
          const ok = !q || tr.textContent.toLowerCase().includes(q);
          tr.style.display = ok ? "" : "none";
          if (ok) shown++;
        });
        if (counter) counter.textContent = `Showing ${shown} of ${rows.length} rows`;
      };
      input.dataset.rtqiFilterBound = "1";
      input.addEventListener("input", apply);
    });

    // 5. Scrollspy for sidebar TOC
    const tocLinks = document.querySelectorAll(".toc-list a[href^='#']");
    if (tocLinks.length > 0 && "IntersectionObserver" in window) {
      const linkMap = {};
      tocLinks.forEach((a) => {
        linkMap[a.getAttribute("href").slice(1)] = a;
      });
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              tocLinks.forEach((a) => a.classList.remove("active"));
              const active = linkMap[entry.target.id];
              if (active) active.classList.add("active");
            }
          });
        },
        { rootMargin: "-85px 0px -68% 0px", threshold: 0 }
      );
      document.querySelectorAll(".doc-main h2[id], .doc-main h3[id]").forEach((h) => observer.observe(h));
    }
  });
})();
