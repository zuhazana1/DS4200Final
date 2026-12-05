// Bluebikes and the T: the small bits of JavaScript the page uses.
// 1. draws the station map at the top, 2. moves the chapter line in the menu,
// 3. fits each chart's frame to the chart's size (and shrinks wide charts on phones).

{
  // 1. station map at the top: every Bluebikes station in Boston and Cambridge, sized by sample trips
  const el = document.getElementById("heroMap");
  if (typeof HERO !== "undefined") {
    const r = t => (0.55 + Math.sqrt(t) * 0.2).toFixed(2);
    const st = [...HERO.st].sort((a, b) => b[3] - a[3]);
    let s = `<svg viewBox="-2 -2 ${HERO.w + 4} ${HERO.h + 4}" xmlns="http://www.w3.org/2000/svg">`;
    s += st.map(([x, y, n, t]) => `<circle cx="${x}" cy="${y}" r="${r(t)}" fill="${n ? "#009E73" : "#CC3311"}" fill-opacity=".8" stroke="#fff" stroke-width=".25"/>`).join("");
    s += HERO.t.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.35" fill="#fff" stroke="#333" stroke-width=".3"/><text x="${x}" y="${y}" font-size="1.9" font-weight="700" fill="#333" text-anchor="middle" dominant-baseline="central" font-family="Helvetica, Arial, sans-serif">T</text>`).join("");
    el.innerHTML = s + "</svg>";
  }

  // 2. chapter line: fill up to the chapter you're reading
  const links = [...document.querySelectorAll("#stops a")];
  const fill = document.getElementById("fill");
  const update = () => {
    let cur = -1;
    links.forEach((a, i) => { const t = document.querySelector(a.getAttribute("href")); if (t && t.getBoundingClientRect().top < 140) cur = i; });
    links.forEach((a, i) => { a.classList.toggle("on", i === cur); a.classList.toggle("done", i < cur); });
    fill.style.width = cur >= 0 ? (links[cur].offsetLeft + links[cur].offsetWidth / 2 - 14) + "px" : "0";
  };
  addEventListener("scroll", update, { passive: true });
  addEventListener("resize", update);
  update();
}

{
  // 3. fit each chart's iframe to the chart: same height, and shrink wide charts on narrow screens
  const fit = f => {
    try {
      const d = f.contentDocument; if (!d || !d.body) return;
      d.body.style.zoom = 1; d.body.style.marginLeft = "8px";
      let h = 0, w = 0;
      for (const e of d.body.children) {
        if (e.id === "vg-tooltip-element" || e.classList.contains("tip") || e.tagName === "SCRIPT") continue;
        const r = e.getBoundingClientRect(); if (r.height) h = Math.max(h, r.bottom);
        const marks = e.matches && e.matches("svg, canvas") ? [e] : (e.querySelectorAll ? [...e.querySelectorAll("svg, canvas, .vega-bindings")] : []);
        for (const m of marks) w = Math.max(w, m.getBoundingClientRect().right);
      }
      const z = w > f.clientWidth + 2 ? f.clientWidth / w : 1;
      d.body.style.zoom = z;
      if (z === 1) d.body.style.marginLeft = Math.max(8, (f.clientWidth - (w - 8)) / 2) + "px"; // center narrow charts
      if (h > 80) f.style.height = Math.ceil(h * z + 14) + "px";
    } catch (err) { /* different origin: keep the fixed height */ }
  };
  document.querySelectorAll("iframe.chart-frame").forEach(f => {
    f.addEventListener("load", () => {
      fit(f); setTimeout(() => fit(f), 700); setTimeout(() => fit(f), 2000);
    });
  });
  let t; addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => document.querySelectorAll("iframe.chart-frame").forEach(fit), 200); });
}
