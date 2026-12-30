/* RTQI_IIITS Sync Theme Init — Light theme default; Dark only when user opts in */
(function () {
  try {
    if (localStorage.getItem("rtqi-theme") === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
  } catch (e) {}
})();
