# RTQI_WEBSITE — Unified Offline Engineering Portal

Self-contained, offline-ready HTML documentation portal for **RTQI_IIITS** (Real-Time Quality Inspection — Pothole Detection & Road Quality Index).

> **Zero Raw Docs Policy:** Every Excel workbook, Word specification, Markdown document, CSV BOM/CPL table, JSON verification report, Python POC, DTS overlay, YAML config, shell script, DRC report, drill file, and schematic PDF text extraction is converted into a native, searchable, printable HTML page. All **16** 3D CAD assembly exports (`.glb`, `.obj`, `.mtl`, `.stl`, `.step`) across V4, V3, Rev2 RPi5 HAT, and Jetson HAT Rev2_Prod live exclusively inside `hw-portal/3D/Assembly/` and are linked directly from the main website.

## Quick Start
Open [index.html](index.html) directly in any modern browser — no internet connection, build step, or web server required.

## Highlights
- **Default Light Theme (`tokens.css`):** Crisp **Light Mode** default (`theme-init.js`), synced optional Dark Mode toggle (`localStorage["rtqi-theme"]`) across all **81** HTML pages incl. all 4 WebGL2 3D viewers (`27/27` WCAG 2.1 AA pairs passing).
- **Unified Expandable Left Panel (`nav-tree.js`):** Single-source left navigation tree covering **HW Engineering Portal** (`25` pages + `4` 3D viewers) and **SW Engineering Portal V3** (`sw-portal/` + `13` V3 docs) with live menu filtering.
- **Global Offline Search (`Ctrl+K` / `/`):** **341** indexed pages and sections across all **81** pages.

## Latest Module Status
- **RTQI_SW V3 (`sw-portal/` + 13 docs in `pages/docs/software/`):** Built exclusively from `RTQI_SW/V3/` (`v1.0.0`, Dec 29, 2026) — **`30.3 ms / 33.0 FPS` NCNN @ 416** (**3.95× faster** than `.pt @ 416`), fused **YOLO26n** weights note, **`23/23` pytest passing** (`1.78s` on RPi5), **16 SQLite sessions**, 8 official V3 images + 4 generated analytical charts (`sw-portal/assets/images/`), one-command `./setup.sh` + 5 independent control scripts, and tabbed YAML/script/log snapshots.
- **RPi5 HAT V4 (`hw-portal/pages/rpi5-hat-v4*.html`):** **`100%` routed (`44/44` non-NC nets, `513` segs, `139` vias)** · **`21/21 PASS`** · `76` items (`62` pop + `14` TPs) · `NEO-F10N-01B` + `ISM330DHCXTR` · `₹2,760` raw LCSC BOM · `₹16,177` landed · 4K PBR textures, 5× 2K+ renders incl. Close-Up Macro.
- **RPi5 HAT V3 (`hw-portal/pages/rpi5-hat-v3*.html`):** **`23/23 PASS`** · `174` footprints (`60` ENIG TPs + 3 tap headers) · `₹5,449` raw LCSC BOM · `₹28,105` landed.
- **RPi5 HAT Rev2 & Jetson HAT (`Rev 2A`):** Updated **Rev 2A** Jetson BOM (`55` items, `98` fitted parts, INR pricing, links, `179` evaluated formulas), 2 WebGL2 viewers, and all **16** CAD assemblies in `hw-portal/3D/Assembly/`.

## Asset & File Inventory
- **Files:** `81` `.html`, `68` `.png`, `4` `.jpg`, `16` 3D CAD artifacts (`.glb`/`.obj`/`.mtl`/`.stl`/`.step`), `8` `.js`, `4` `.css` (+ this `README.md`)
- **Search Index:** `341` entries across `81` HTML pages.
