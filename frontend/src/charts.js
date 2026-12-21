let uid = 0;
const MUTED = 'style="fill:var(--muted)"';

// Jauge circulaire (arc de 270 degres). Appeler animateGauges(root) apres insertion.
export function gauge(pct, center = '') {
  const R = 88, C = 2 * Math.PI * R, ARC = C * 0.75;
  const off = ARC * (1 - Math.min(100, Math.max(0, pct)) / 100);
  return `<div class="gauge"><svg viewBox="0 0 220 220">
    <circle class="spin" cx="110" cy="110" r="104" fill="none" stroke-width="1.5" stroke-dasharray="2 7" style="stroke:var(--accent);opacity:.4"/>
    <circle cx="110" cy="110" r="${R}" fill="none" stroke="rgba(124,141,181,.22)" stroke-width="12" stroke-linecap="round" stroke-dasharray="${ARC} ${C}" transform="rotate(135 110 110)"/>
    <circle class="prog" data-off="${off}" cx="110" cy="110" r="${R}" fill="none" stroke-width="12" stroke-linecap="round" stroke-dasharray="${ARC} ${C}" transform="rotate(135 110 110)" style="stroke:var(--accent);stroke-dashoffset:${ARC}px"/>
  </svg><div class="in">${center}</div></div>`;
}

export function animateGauges(root) {
  root.querySelectorAll('.prog').forEach(p =>
    requestAnimationFrame(() => requestAnimationFrame(() => { p.style.strokeDashoffset = `${p.dataset.off}px`; })));
}

// Courbe en aire, values entre 0 et 1
export function areaChart(values, w = 640, h = 150) {
  const id = `ag${uid++}`, L = 38, R = 8, T = 8, B = 20, n = values.length - 1;
  const X = i => L + (i * (w - L - R)) / n;
  const Y = v => h - B - v * (h - T - B);
  const line = values.map((v, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join(' ');
  const area = `${line} L${X(n)} ${Y(0)} L${X(0)} ${Y(0)} Z`;
  const grid = [0, .25, .5, .75, 1].map(v => `
    <line x1="${L}" x2="${w - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="rgba(124,141,181,.22)"/>
    <text x="${L - 5}" y="${Y(v) + 4}" font-size="10" text-anchor="end" ${MUTED}>${Math.round(v * 100)}%</text>`).join('');
  const xl = [0, Math.round(n / 2), n].map(i =>
    `<text x="${X(i)}" y="${h - 4}" font-size="10" text-anchor="middle" ${MUTED}>${i}</text>`).join('');
  return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto">
    <defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#8b5cf6" stop-opacity=".45"/><stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></linearGradient></defs>
    ${grid}${xl}<path d="${area}" fill="url(#${id})"/>
    <path d="${line}" fill="none" stroke="#a78bfa" stroke-width="2.5"/></svg>`;
}

// Courbes multiples. series : [{ name, color, points: [[x, y], ...] }]
export function lineChart(series, w = 640, h = 280) {
  const L = 46, R = 14, T = 12, B = 30;
  const xs = [...new Set(series.flatMap(s => s.points.map(p => p[0])))].sort((a, b) => a - b);
  const xmax = xs.at(-1) || 1;
  const X = x => L + (x / xmax) * (w - L - R);
  const Y = y => h - B - y * (h - T - B);
  const grid = [0, .25, .5, .75, 1].map(v => `
    <line x1="${L}" x2="${w - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="rgba(124,141,181,.22)"/>
    <text x="${L - 6}" y="${Y(v) + 4}" font-size="11" text-anchor="end" ${MUTED}>${Math.round(v * 100)}%</text>`).join('');
  const xl = xs.map(x => `<text x="${X(x)}" y="${h - 8}" font-size="11" text-anchor="middle" ${MUTED}>${+(x * 100).toFixed(1)}%</text>`).join('');
  const lines = series.map(s => {
    const d = s.points.map((p, i) => `${i ? 'L' : 'M'}${X(p[0]).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join(' ');
    return `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.5"/>` +
      s.points.map(p => `<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="3.5" fill="${s.color}"/>`).join('');
  }).join('');
  return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto">${grid}${xl}${lines}</svg>`;
}
