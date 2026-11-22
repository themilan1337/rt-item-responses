// Set the theme before first paint: address, saved choice, else the system setting.
// Loaded as a plain (blocking) script in the <head> of every page, so there is no flash of the wrong theme.
(function () {
  // ?theme=dark or ?theme=light in the address wins (handy for screenshots and links).
  var t = (location.search.match(/[?&]theme=(light|dark)/) || [])[1] || null;
  if (!t) { try { t = localStorage.getItem("theme"); } catch { /* storage blocked: fall back below */ } }
  if (t !== 'light' && t !== 'dark') {
    t = window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  document.documentElement.setAttribute('data-theme', t);
})();
