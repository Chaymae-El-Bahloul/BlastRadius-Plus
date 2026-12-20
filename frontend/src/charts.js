let uid = 0;

// Courbe en aire (SVG pur, aucune dependance). values : 0..1
export function areaChart(values, w = 600, h = 140) {
  const id = `ag${uid++}`, pad = 6, n = values.length - 1;
  const pts = values.map((v, i) => [pad + (i * (w - 2 * pad)) / n, h - pad - v * (h - 2 * pad)]);
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
  const area = `${line} L${w - pad} ${h - pad} L${pad} ${h - pad} Z`;
  const grid = [0, .25, .5, .75, 1].map(v => {
    const y = h - pad - v * (h - 2 * pad);
    return `<line x1="0" x2="${w}" y1="${y}" y2="${y}" stroke="rgba(120,150,255,.15)"/>`;
  }).join('');
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" style="width:100%;height:100%">
    <defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#8a4dff" stop-opacity=".45"/><stop offset="1" stop-color="#8a4dff" stop-opacity="0"/>
    </linearGradient></defs>${grid}
    <path d="${area}" fill="url(#${id})"/>
    <path d="${line}" fill="none" stroke="#b07cff" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
  </svg>`;
}
