/* =====================================================================
   RTQI_IIITS Unified Expandable Left Navigation Panel
   Single source of truth for ALL 81 HTML pages:
     • Master Hub & 7 summary pages (replaces #sidebar nav)
     • All 39 converted doc pages (replaces #sidebar nav)
     • All 25 HW Engineering Portal pages (mounts docked left panel)
     • SW Engineering Portal (replaces #swSidebar nav; keeps scrollspy!)
     • All 4 WebGL2 3D Viewers (slide-out drawer toggled from HUD)
   Zero external dependencies · Offline file:// safe
   ===================================================================== */
(function () {
  "use strict";

  const ICON = {
    home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/></svg>',
    hw: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>',
    sw: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    eval: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>',
    plan: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>',
    pcb: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2 2 7l10 5 10-5-10-5Z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/></svg>',
    code: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>',
    road: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/><path d="M9 3v15M15 6v15"/></svg>',
    docs: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>',
    search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>',
    moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
    rupee: '<span style="width:15px;text-align:center;font-size:14px;font-weight:800;line-height:1;" aria-hidden="true">₹</span>',
  };

  const HW_TREE = [
    {
      id: "hw-core",
      title: "HW Portal Core",
      items: [
        ["hw-portal/index.html", "Overview"],
        ["hw-portal/pages/hardware-discovery.html", "Phase 0 Discovery"],
        ["hw-portal/pages/hardware-review.html", "Rev2_Prod HW Review"],
        ["hw-portal/pages/schematic-circuit-analysis.html", "Schematic & DNP Analysis"],
        ["hw-portal/pages/pcb-mechanical-fit.html", "PCB Dimensions & Fit"],
        ["hw-portal/pages/jetson-bringup.html", "Jetson Nano B01 Bring-up"],
        ["hw-portal/pages/migration.html", "Pi → Jetson Migration"],
        ["hw-portal/pages/architecture.html", "System Architecture"],
        ["hw-portal/pages/srs-hrs.html", "SRS & HRS Specification"],
        ["hw-portal/pages/diagrams.html", "Diagrams & Studio Renders"],
        ["hw-portal/pages/roadmap.html", "14-Stage Roadmap"],
        ["hw-portal/pages/execution-guide.html", "Execution Guide"],
        ["hw-portal/pages/workbook.html", "Workbook (29 Sheets)"],
      ],
    },
    {
      id: "hw-rpi5",
      title: "RPi5_HAT Docs",
      items: [
        ["pages/docs/hardware/rpi5-hardware-review.html", "RPi 5 HW Design Review"],
        ["pages/docs/hardware/rpi5-bringup.html", "RPi 5 HAT Bring-Up"],
        ["pages/docs/hardware/jetson-to-rpi5-migration.html", "Jetson → RPi 5 Matrix"],
        ["pages/docs/hardware/schematic-circuit-analysis.html", "Schematic & DNP Gallery"],
        ["pages/docs/hardware/test-report-and-poc.html", "Test Report & POC"],
        ["pages/docs/hardware/circuit-test-results.html", "Circuit Tests (23/25)"],
        ["pages/docs/hardware/final-integrity-report.html", "Board Integrity (10/10)"],
        ["pages/docs/hardware/build-2layer-report.html", "2-Layer Build Report"],
        ["pages/docs/hardware/upgrade-v2-report.html", "Upgrade v2 Report"],
        ["pages/docs/hardware/rtqi-rpi5-hat-rev1-2layer-bom.html", "Rev1 BOM (98 Rows)"],
        ["pages/docs/hardware/rtqi-rpi5-hat-rev1-2layer-cpl.html", "Pick & Place (CPL)"],
        ["pages/docs/hardware/rtqi-rpi5-hat-poc.html", "Driver POC (Python)"],
        ["pages/docs/hardware/rtqi-rpi5-hat-dts.html", "Device Tree Overlay"],
        ["pages/docs/hardware/eeprom-settings.html", "CAT24C32 EEPROM"],
      ],
    },
    {
      id: "hw-v4",
      title: "RPi5 HAT V4 (Low-Cost)",
      items: [
        ["hw-portal/pages/rpi5-hat-v4.html", "V4 Overview & 3D"],
        ["hw-portal/pages/rpi5-hat-v4-hardware-review.html", "V4 HW Design Review"],
        ["hw-portal/pages/rpi5-hat-v4-bringup-guide.html", "V4 14 TPs & Bring-Up"],
        ["hw-portal/pages/rpi5-hat-v4-verification.html", "V4 Verification (21/21)"],
        ["hw-portal/pages/rpi5-hat-v4-bom-budget.html", "V4 BOM, CPL & Budget"],
        ["hw-portal/pages/rpi5-hat-v4-config-fab.html", "V4 Config, DTS & Fab"],
      ],
    },
    {
      id: "hw-v3",
      title: "RPi5 HAT V3 (Isolated)",
      items: [
        ["hw-portal/pages/rpi5-hat-v3.html", "V3 Overview & 3D"],
        ["hw-portal/pages/rpi5-hat-v3-hardware-review.html", "V3 HW Design Review"],
        ["hw-portal/pages/rpi5-hat-v3-bringup-guide.html", "V3 60 TPs & Bring-Up"],
        ["hw-portal/pages/rpi5-hat-v3-verification.html", "V3 Verification (23/23)"],
        ["hw-portal/pages/rpi5-hat-v3-bom-budget.html", "V3 BOM, CPL & Budget"],
        ["hw-portal/pages/rpi5-hat-v3-config-fab.html", "V3 Config, DTS & Fab"],
      ],
    },
    {
      id: "hw-3d",
      title: "3D PCB Viewers",
      items: [
        ["hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html", "V4 3D Viewer (Low-Cost)"],
        ["hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html", "V3 3D Viewer (Isolated)"],
        ["hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "Rev2 Std 3D Viewer"],
        ["hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html", "Rev2 Zoned 3D Viewer"],
      ],
    },
    {
      id: "hw-archive",
      title: "Jetson Archive",
      items: [
        ["pages/docs/hardware/rtqi-jetson-hat-bom-xlsx.html", "Production BOM (XLSX)"],
        ["pages/docs/hardware/rtqi-jetson-hat-kicad-bom.html", "KiCad BOM (Rev2_Prod)"],
        ["pages/docs/hardware/rtqi-jetson-hat-pick-place.html", "Pick & Place (Rev2)"],
        ["pages/docs/hardware/rtqi-jetson-hat-schematic-pdf.html", "A3 Schematic Data"],
        ["pages/docs/hardware/rtqi-jetson-hat-drc-report.html", "Altium DRC Report"],
        ["pages/docs/hardware/rtqi-jetson-hat-kicad-drc.html", "KiCad DRC Evidence"],
        ["pages/docs/hardware/rtqi-jetson-hat-npth-drill.html", "NPTH Drill Holes"],
        ["pages/docs/hardware/rtqi-jetson-hat-fidelity-audit.html", "Net Fidelity Audit"],
      ],
    },
    {
      id: "hw-editions",
      title: "Full Web Editions",
      items: [
        ["pages/docs/planning/pothole-detection-system-engineering-documentation.html", "Engineering Spec (Full)"],
        ["pages/docs/planning/pothole-detection-system-technical-workbook.html", "29-Sheet Workbook (Eval)"],
      ],
    },
  ];

  const SW_TREE = [
    {
      id: "sw-sections",
      title: "SW V3 Portal Sections",
      items: [
        ["sw-portal/index.html#overview", "V3 Overview"],
        ["sw-portal/index.html#benchmark", "RPi5 Benchmark (33 FPS)"],
        ["sw-portal/index.html#severity", "Severity Calculator"],
        ["sw-portal/index.html#models", "Auto-Backend & Models"],
        ["sw-portal/index.html#scripts", "Setup & Control Scripts"],
        ["sw-portal/index.html#config", "Config Map & Defaults"],
        ["sw-portal/index.html#gui", "PySide6 GUI & HUD"],
        ["sw-portal/index.html#database", "SQLite Sessions (16)"],
        ["sw-portal/index.html#testing", "Pytest Suite (23/23)"],
        ["sw-portal/index.html#companion-docs", "V3 Docs Library (13)"],
      ],
    },
    {
      id: "sw-docs",
      title: "SW V3 Web Docs (13)",
      items: [
        ["pages/docs/software/v3-beginner-setup-guide.html", "V3 Beginner Setup Guide"],
        ["pages/docs/software/v3-config-and-model-guide.html", "V3 Config & Model Guide"],
        ["pages/docs/software/v3-benchmarks-and-results.html", "V3 Benchmarks & Results"],
        ["pages/docs/software/v3-scripts-and-artifacts.html", "V3 Scripts & Artifacts"],
        ["pages/docs/software/pipeline-and-db.html", "Pipeline & SQLite WAL"],
        ["pages/docs/software/module-reference.html", "Module & API Reference"],
        ["pages/docs/software/rpi5-setup-and-tuning.html", "RPi 5 Setup & Tuning"],
        ["pages/docs/software/gps-imu-wiring.html", "GPS & IMU Wiring"],
        ["pages/docs/software/usage-and-config.html", "Usage & Config Guide"],
        ["pages/docs/software/deployment-and-testing.html", "Deployment & Testing"],
        ["pages/docs/software/testing-and-verification.html", "Testing (23/23 Pytest)"],
        ["pages/docs/software/settings-yaml.html", "YAML Configs (3)"],
        ["pages/docs/software/sw-docs-index.html", "V3 Docs Hub & Changelog"],
      ],
    },
    {
      id: "sw-related",
      title: "Related Plans & Arch",
      items: [
        ["pages/docs/planning/architecture.html", "SW V3 Architecture"],
        ["pages/docs/planning/roadmap.html", "Phased SW V3 Roadmap"],
        ["pages/docs/evaluation/rpi5-4gb-execution-plan.html", "RPi 5 (4 GB) Plan"],
        ["pages/docs/evaluation/rpi5-vs-jetson-nano-evaluation.html", "RPi 5 vs Jetson Eval"],
      ],
    },
  ];

  const ESC = (s) => String(s).replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));

  function detectPaths() {
    const script = document.querySelector('script[src*="nav-tree.js"]');
    let rootPrefix = "";
    if (script) {
      const src = script.getAttribute("src") || "";
      const idx = src.indexOf("assets/js/nav-tree.js");
      if (idx !== -1) rootPrefix = src.slice(0, idx);
    }
    const cleanPath = decodeURIComponent(location.pathname).replace(/\\/g, "/");
    const marker = cleanPath.toLowerCase().lastIndexOf("/rtqi_website/");
    let curRel = "";
    if (marker !== -1) {
      curRel = cleanPath.slice(marker + "/rtqi_website/".length);
    } else {
      // Fallback for http servers mounted at RTQI_WEBSITE root
      curRel = cleanPath.replace(/^\/+/, "");
    }
    if (!curRel) curRel = "index.html";
    return { rootPrefix, curRel };
  }

  function renderPortalGroup(cls, rootHref, iconSvg, title, groups, ctx) {
    const { rootPrefix, curRel, isSwPortal } = ctx;
    let groupActive = curRel === rootHref;
    const subHtml = groups.map((g) => {
      let subActive = false;
      const itemsHtml = g.items.map(([href, label]) => {
        const [pathPart, hashPart] = href.split("#");
        const isCurrentPage = curRel === pathPart && !hashPart;
        const isSwAnchor = isSwPortal && pathPart === "sw-portal/index.html" && !!hashPart;
        const finalHref = isSwAnchor ? `#${hashPart}` : `${rootPrefix}${href}`;
        const active = isCurrentPage || (isSwAnchor && hashPart === "overview");
        if (curRel === pathPart) {
          subActive = true;
          groupActive = true;
        }
        const clsList = isSwAnchor ? "nt-item nav-link" : "nt-item";
        const actCls = active ? " active" : "";
        const ariaCurr = isCurrentPage ? ' aria-current="page"' : "";
        return `<a class="${clsList}${actCls}" href="${ESC(finalHref)}"${ariaCurr} data-nt-label="${ESC(label.toLowerCase())}">${ESC(label)}</a>`;
      }).join("");
      const openSub = subActive ? " open" : "";
      return `<details class="nt-sub" data-nt-sub="${g.id}"${openSub}>
        <summary><span>${ESC(g.title)}</span><span class="nt-sub-cnt">${g.items.length}</span></summary>
        <div class="nt-sub-list">${itemsHtml}</div>
      </details>`;
    }).join("");

    const openAttr = groupActive ? " open" : "";
    const portalCurr = curRel === rootHref ? ' aria-current="page"' : "";
    return `<details class="nt-portal ${cls}" data-nt-portal="${cls}"${openAttr}>
      <summary>
        <a class="nt-portal-link" href="${ESC(rootPrefix + rootHref)}"${portalCurr}>${iconSvg}<span>${ESC(title)}</span></a>
        <span class="nt-chev" aria-hidden="true">▸</span>
      </summary>
      <div class="nt-portal-body">${subHtml}</div>
    </details>`;
  }

  function buildNavMarkup(ctx, includeQuickActions) {
    const { rootPrefix, curRel } = ctx;
    const flat = (href, icon, label) => {
      const act = curRel === href ? " active" : "";
      const curr = curRel === href ? ' aria-current="page"' : "";
      return `<a class="nt-flat-link${act}" href="${ESC(rootPrefix + href)}"${curr} data-nt-label="${ESC(label.toLowerCase())}">${icon}<span>${ESC(label)}</span></a>`;
    };

    const filterHtml = `<div class="rtqi-nav-filter-wrap">
      <input type="search" class="rtqi-nav-filter" id="rtqiNavFilter" aria-label="Filter left panel navigation" placeholder="Filter menu (HW, SW, BOM, 3D)…">
      <div class="rtqi-nav-filter-meta" id="rtqiNavFilterMeta"></div>
    </div>`;

    const bodyHtml = `
      <div class="nt-section-lbl">Overview</div>
      ${flat("index.html", ICON.home, "Project Home")}
      <div class="nt-section-lbl">Full Portals (Expandable)</div>
      ${renderPortalGroup("nt-hw", "hw-portal/index.html", ICON.hw, "HW Engineering Portal", HW_TREE, ctx)}
      ${renderPortalGroup("nt-sw", "sw-portal/index.html", ICON.sw, "SW Engineering Portal", SW_TREE, ctx)}
      <div class="nt-section-lbl">Platform Decisions</div>
      ${flat("pages/evaluation.html", ICON.eval, "RPi 5 vs Jetson Nano")}
      ${flat("pages/rpi5-4gb-plan.html", ICON.plan, "RPi 5 (4 GB) Only Plan")}
      <div class="nt-section-lbl">Engineering Summaries</div>
      ${flat("pages/hardware.html", ICON.pcb, "Hardware (RPi5_HAT)")}
      ${flat("pages/software.html", ICON.code, "Software (RTQI_SW V3)")}
      ${flat("pages/planning.html", ICON.road, "Planning & Roadmap")}
      <div class="nt-section-lbl">Finance &amp; Library</div>
      ${flat("pages/budget.html", ICON.rupee, "Budget & Costing (INR)")}
      ${flat("pages/docs/budget/rtqi-pcb-manufacture-cost-estimate.html", ICON.rupee, "PCB Cost Workbook (7)")}
      ${flat("pages/docs/budget/cost-estimate-report.html", ICON.docs, "Cost Estimate Report")}
      ${flat("pages/reports.html", ICON.docs, "All Web Docs (Library)")}
    `;

    const quickHtml = includeQuickActions ? `<div class="nt-quick-actions">
      <button type="button" class="nt-qa-btn" data-search-trigger aria-label="Search all pages">${ICON.search}<span>Ctrl+K</span></button>
      <button type="button" class="nt-qa-btn" data-theme-toggle aria-label="Toggle dark mode">${ICON.moon}<span>Theme</span></button>
    </div>` : "";

    return { filterHtml, bodyHtml, quickHtml };
  }

  function wireFilter(container) {
    const input = container.querySelector("#rtqiNavFilter");
    const meta = container.querySelector("#rtqiNavFilterMeta");
    if (!input) return;

    const allLinks = Array.from(container.querySelectorAll("[data-nt-label]"));
    const portals = Array.from(container.querySelectorAll("details.nt-portal"));
    const subs = Array.from(container.querySelectorAll("details.nt-sub"));

    // Snapshot default open states so clearing filter restores them cleanly
    const origOpen = new Map();
    [...portals, ...subs].forEach((d) => origOpen.set(d, d.open));

    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      if (!q) {
        allLinks.forEach((a) => { a.style.display = ""; });
        subs.forEach((s) => { s.style.display = ""; s.open = !!origOpen.get(s); });
        portals.forEach((p) => { p.style.display = ""; p.open = !!origOpen.get(p); });
        if (meta) { meta.style.display = "none"; meta.textContent = ""; }
        return;
      }

      let matches = 0;
      allLinks.forEach((a) => {
        const hay = `${a.dataset.ntLabel} ${a.getAttribute("href") || ""}`.toLowerCase();
        const show = hay.includes(q);
        a.style.display = show ? "" : "none";
        if (show) matches++;
      });
      subs.forEach((s) => {
        const has = Array.from(s.querySelectorAll("[data-nt-label]")).some((a) => a.style.display !== "none");
        s.style.display = has ? "" : "none";
        if (has) s.open = true;
      });
      portals.forEach((p) => {
        const has = Array.from(p.querySelectorAll("[data-nt-label]")).some((a) => a.style.display !== "none");
        p.style.display = has ? "" : "none";
        if (has) p.open = true;
      });
      if (meta) {
        meta.style.display = "block";
        meta.textContent = matches ? `${matches} matching link${matches === 1 ? "" : "s"}` : "No matching links";
      }
    });
  }

  function preventSummaryLinkToggle(container) {
    container.querySelectorAll(".nt-portal > summary > a.nt-portal-link").forEach((a) => {
      a.addEventListener("click", (e) => {
        // Navigating directly to portal overview shouldn't swallow click to toggle <details>
        e.stopPropagation();
      });
    });
  }

  function scrollActiveIntoView(container) {
    const active = container.querySelector(".nt-item.active, .nt-flat-link.active");
    if (active && typeof active.scrollIntoView === "function") {
      setTimeout(() => active.scrollIntoView({ block: "nearest" }), 60);
    }
  }

  function mount() {
    const { rootPrefix, curRel } = detectPaths();
    const isSwPortal = curRel === "sw-portal/index.html";
    const curLower = curRel.toLowerCase();
    const isViewer = curLower.includes("/3d-viewers/") || curLower.includes("/3d/");
    const isHwPortal = curLower.startsWith("hw-portal/") && !isViewer;
    const ctx = { rootPrefix, curRel, isSwPortal };

    // CASE 1: Master Hub, 7 summary pages, 39 web docs (#sidebar exists)
    const hubSidebar = document.getElementById("sidebar");
    if (hubSidebar) {
      const nav = hubSidebar.querySelector("nav.nav");
      if (nav) {
        const { filterHtml, bodyHtml } = buildNavMarkup(ctx, false);
        const existingFilter = hubSidebar.querySelector(".rtqi-nav-filter-wrap");
        if (existingFilter) existingFilter.remove();
        nav.insertAdjacentHTML("beforebegin", filterHtml);
        nav.innerHTML = bodyHtml;
        nav.style.padding = "6px 9px 14px";
        preventSummaryLinkToggle(hubSidebar);
        wireFilter(hubSidebar);
        scrollActiveIntoView(hubSidebar);
      }
      return;
    }

    // CASE 2: SW Engineering Portal (#swSidebar exists)
    const swSidebar = document.getElementById("swSidebar");
    if (swSidebar) {
      const { filterHtml, bodyHtml, quickHtml } = buildNavMarkup(ctx, true);
      const brandHtml = `<div class="brand">
        <a href="${ESC(rootPrefix + "index.html")}" style="text-decoration:none;">
          <div class="brand-title">RTQI_IIITS</div>
        </a>
        <span class="badge">SW V3 • v1.0.0</span>
      </div>`;
      swSidebar.innerHTML = `${brandHtml}${filterHtml}<div class="rtqi-nav-scroll" role="navigation" aria-label="Portal navigation">${bodyHtml}</div>${quickHtml}`;
      preventSummaryLinkToggle(swSidebar);
      wireFilter(swSidebar);
      scrollActiveIntoView(swSidebar);
      return;
    }

    // CASE 3: HW Engineering Portal (13 pages) & WebGL2 3D Viewers (2 pages)
    if (isHwPortal || isViewer) {
      const { filterHtml, bodyHtml, quickHtml } = buildNavMarkup(ctx, !isViewer);
      const panel = document.createElement("aside");
      panel.className = "rtqi-side-panel";
      panel.id = "rtqiSidePanel";
      panel.setAttribute("aria-label", "RTQI portal navigation");
      panel.innerHTML = `
        <button type="button" class="rtqi-side-close" id="rtqiSideClose" aria-label="Close navigation panel">&times;</button>
        <div class="nt-brand">
          <a href="${ESC(rootPrefix + "index.html")}">
            <div class="nt-badge">Dec 2026 • v2.0 Unified</div>
            <div class="nt-title">RTQI_IIITS</div>
            <div class="nt-subtxt">Real-Time Quality Inspection<br>Master Engineering Portal</div>
          </a>
        </div>
        ${filterHtml}
        <nav class="nt-scroll" aria-label="Portal navigation">${bodyHtml}</nav>
        ${quickHtml}
      `;
      const backdrop = document.createElement("div");
      backdrop.className = "rtqi-side-backdrop";
      document.body.prepend(backdrop);
      document.body.prepend(panel);

      const closeBtn = panel.querySelector("#rtqiSideClose");
      const setOpen = (open) => {
        panel.classList.toggle("open", open);
        backdrop.classList.toggle("open", open);
        if (toggleBtn) toggleBtn.setAttribute("aria-expanded", String(open));
      };

      let toggleBtn = null;
      if (isHwPortal) {
        document.body.classList.add("rtqi-hw-docked");
        const headerBrand = document.querySelector(".site-header .header-inner");
        if (headerBrand) {
          toggleBtn = document.createElement("button");
          toggleBtn.type = "button";
          toggleBtn.className = "rtqi-panel-toggle";
          toggleBtn.setAttribute("aria-controls", "rtqiSidePanel");
          toggleBtn.setAttribute("aria-expanded", "false");
          toggleBtn.innerHTML = "☰ Panel";
          headerBrand.prepend(toggleBtn);
        }
      } else {
        document.body.classList.add("rtqi-viewer-drawer");
        const hudNav = document.querySelector("#hud .hud-nav");
        if (hudNav) {
          toggleBtn = document.createElement("a");
          toggleBtn.href = "#";
          toggleBtn.setAttribute("role", "button");
          toggleBtn.setAttribute("aria-controls", "rtqiSidePanel");
          toggleBtn.setAttribute("aria-expanded", "false");
          toggleBtn.textContent = "☰ All Pages";
          hudNav.prepend(toggleBtn);
        }
      }

      if (toggleBtn) {
        toggleBtn.addEventListener("click", (e) => {
          e.preventDefault();
          setOpen(!panel.classList.contains("open"));
        });
      }
      if (closeBtn) closeBtn.addEventListener("click", () => setOpen(false));
      backdrop.addEventListener("click", () => setOpen(false));
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && panel.classList.contains("open")) setOpen(false);
      });

      preventSummaryLinkToggle(panel);
      wireFilter(panel);
      scrollActiveIntoView(panel);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();
