// Petits composants graphiques SVG (sans dépendance)
export function gauge(valuePct, color = "#38bdf8", inner = "") {
  const C = 2 * Math.PI * 88;
  return `<div class="gauge" style="--accent:${color}">
    <svg viewBox="0 0 220 220">
      <circle class="spin" cx="110" cy="110" r="104" fill="none" stroke="${color}" stroke-opacity=".55" stroke-width="2" stroke-dasharray="5 11"/>
      <circle cx="110" cy="110" r="88" fill="none" stroke="${color}" stroke-opacity=".15" stroke-width="14"/>
      <circle class="prog" data-c="${C}" data-v="${valuePct}" cx="110" cy="110" r="88" fill="none" stroke="${color}" stroke-width="14" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}" transform="rotate(-90 110 110)"/>
      <circle cx="110" cy="110" r="70" fill="none" stroke="#8b5cf6" stroke-opacity=".5" stroke-width="2"/>
    </svg><div class="in">${inner}</div></div>`;
}
export function animateGauges(root) {
  requestAnimationFrame(() => root.querySelectorAll(".prog").forEach((c) => {
    c.style.strokeDashoffset = +c.dataset.c * (1 - +c.dataset.v / 100);
  }));
}

export function lineChart(series, { w = 600, h = 170, xlabels = [], max = null, unit = "" } = {}) {
  const pad = { l: 34, r: 10, t: 10, b: 24 };
  const n = Math.max(...series.map((s) => s.values.length));
  const m = max ?? (Math.max(...series.flatMap((s) => s.values)) * 1.1 || 1);
  const X = (i) => pad.l + (i * (w - pad.l - pad.r)) / (n - 1);
  const Y = (v) => pad.t + (h - pad.t - pad.b) * (1 - v / m);
  let g = "";
  for (let k = 0; k <= 4; k++) {
    const v = (m * k) / 4, y = Y(v);
    g += `<line x1="${pad.l}" x2="${w - pad.r}" y1="${y}" y2="${y}" stroke="currentColor" stroke-opacity=".12"/><text x="${pad.l - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="currentColor" fill-opacity=".6">${Math.round(v)}${unit}</text>`;
  }
  xlabels.forEach((l, i) => { if (l !== "") g += `<text x="${X(i)}" y="${h - 6}" text-anchor="middle" font-size="10" fill="currentColor" fill-opacity=".6">${l}</text>`; });
  series.forEach((s, si) => {
    const pts = s.values.map((v, i) => `${X(i)},${Y(v)}`).join(" ");
    if (s.area) g += `<polygon points="${X(0)},${Y(0)} ${pts} ${X(s.values.length - 1)},${Y(0)}" fill="${s.color}" fill-opacity=".18"/>`;
    g += `<polyline points="${pts}" fill="none" stroke="${s.color}" stroke-width="2.2" stroke-linejoin="round"/>`;
  });
  return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;color:var(--muted)">${g}</svg>`;
}

export const legend = (items) =>
  `<div class="legend">${items.map(([c, t]) => `<span><i class="dot" style="background:${c}"></i>${t}</span>`).join("")}</div>`;
