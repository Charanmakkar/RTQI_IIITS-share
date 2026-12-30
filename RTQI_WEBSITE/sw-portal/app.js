// RTQI_SW Interactive Documentation Script
// Works alongside ../assets/js/portal-core.js (synced theme, Ctrl+K, lightbox, back-to-top)

document.addEventListener("DOMContentLoaded", () => {
  // 1. Mobile sidebar drawer
  const menuBtn = document.getElementById("swMenuToggle");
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
    document.querySelectorAll(".nav-link").forEach((l) =>
      l.addEventListener("click", () => setDrawer(false))
    );
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && sidebar.classList.contains("open")) {
        setDrawer(false);
        menuBtn.focus();
      }
    });
  }

  // 2. Live Section Search Filter with empty state
  const searchInput = document.getElementById("docSearch");
  const sections = Array.from(document.querySelectorAll("section.doc-section"));
  const emptyHint = document.getElementById("swEmptySearch");
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      const q = searchInput.value.trim().toLowerCase();
      let shown = 0;
      sections.forEach((sec) => {
        const match = !q || sec.textContent.toLowerCase().includes(q);
        sec.style.display = match ? "" : "none";
        if (match) shown++;
      });
      if (emptyHint) emptyHint.style.display = shown === 0 ? "block" : "none";
    });
  }

  // 3. Copy-to-Clipboard for all <pre> blocks
  document.querySelectorAll("pre").forEach((pre) => {
    if (pre.parentElement && pre.parentElement.classList.contains("code-wrap")) return;
    const wrap = document.createElement("div");
    wrap.className = "code-wrap";
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);

    const btn = document.createElement("button");
    btn.className = "copy-btn";
    btn.type = "button";
    btn.textContent = "Copy";
    btn.addEventListener("click", () => {
      if (window.RTQI_COPY_TEXT) {
        window.RTQI_COPY_TEXT(pre.textContent, btn);
      } else {
        navigator.clipboard.writeText(pre.textContent).then(() => {
          btn.textContent = "Copied!";
          setTimeout(() => (btn.textContent = "Copy"), 1500);
        });
      }
    });
    wrap.appendChild(btn);
  });

  // 4. Active Sidebar Link on Scroll
  const navLinks = document.querySelectorAll(".nav-link");
  if (sections.length && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            navLinks.forEach((l) => l.classList.remove("active"));
            const active = document.querySelector(`.nav-link[href="#${entry.target.id}"]`);
            if (active) active.classList.add("active");
          }
        });
      },
      { rootMargin: "-20% 0px -65% 0px" }
    );
    sections.forEach((s) => observer.observe(s));
  }

  // 5. Interactive Severity Score Calculator with semantic risk tier
  const confSlider = document.getElementById("calcConf");
  const gSlider = document.getElementById("calcG");
  const confVal = document.getElementById("calcConfVal");
  const gVal = document.getElementById("calcGVal");
  const sevOut = document.getElementById("calcSevOut");
  const sevTier = document.getElementById("calcSevTier");

  function updateSeverity() {
    if (!confSlider || !gSlider || !sevOut) return;
    const c = parseFloat(confSlider.value);
    const g = parseFloat(gSlider.value);
    confVal.textContent = c.toFixed(2);
    gVal.textContent = g.toFixed(2) + " G";
    const bonus = Math.max(0, g - 1.0) * 0.5;
    const sev = Math.min(1.0, c * 0.7 + bonus);
    sevOut.textContent = sev.toFixed(3);
    if (sevTier) {
      if (sev < 0.35) {
        sevTier.className = "status-pill pill-green calc-tier";
        sevTier.textContent = "Low Severity";
      } else if (sev < 0.65) {
        sevTier.className = "status-pill pill-amber calc-tier";
        sevTier.textContent = "Moderate";
      } else if (sev < 0.85) {
        sevTier.className = "status-pill pill-red calc-tier";
        sevTier.textContent = "High Severity";
      } else {
        sevTier.className = "status-pill pill-red calc-tier";
        sevTier.textContent = "Critical Impact";
      }
    }
  }

  if (confSlider && gSlider) {
    confSlider.addEventListener("input", updateSeverity);
    gSlider.addEventListener("input", updateSeverity);
    updateSeverity();
  }
});
