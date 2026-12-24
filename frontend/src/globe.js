// Globe 3D en canvas : un point par paquet du graphe, un arc par dépendance.
import { riskColor } from './graphview.js';

export function mountGlobe(canvas, ov, label, calm = false) {
  const ctx = canvas.getContext('2d');
  const text = label.textContent;
  const n = ov.packages.length;
  // Répartition régulière sur la sphère (spirale de Fibonacci)
  const sphere = (i, total) => {
    const y = 1 - (2 * (i + 0.5)) / total, r = Math.sqrt(1 - y * y), a = i * 2.399963;
    return [r * Math.cos(a), y, r * Math.sin(a)];
  };
  const nodes = ov.packages.map((p, i) => ({ ...p, v: sphere(i, n) }));
  const byId = Object.fromEntries(nodes.map(p => [p.id, p]));
  const links = ov.links.map(l => [byId[l.source], byId[l.target]]).filter(([a, b]) => a && b);
  const dust = Array.from({ length: 700 }, (_, i) => sphere(i, 700));

  let yaw = 0, pitch = -0.3, drag = null, hover = null, frame = 0, size = 0;

  const project = ([x, y, z], k = 1) => {
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const x1 = x * cy + z * sy, z1 = z * cy - x * sy;
    const y1 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    const f = 3 / (3 - z2 * k), R = size * 0.36 * k * f;
    return { x: size / 2 + x1 * R, y: size / 2 + y1 * R, z: z2, f };
  };

  function draw() {
    const w = canvas.clientWidth;
    if (w !== size) {
      size = w;
      const d = window.devicePixelRatio || 1;
      canvas.width = canvas.height = w * d;
      ctx.setTransform(d, 0, 0, d, 0, 0);
    }
    ctx.clearRect(0, 0, size, size);
    const halo = ctx.createRadialGradient(size / 2, size / 2, size * 0.1, size / 2, size / 2, size * 0.5);
    halo.addColorStop(0, 'rgba(37,99,235,.35)');
    halo.addColorStop(1, 'rgba(37,99,235,0)');
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, size, size);

    ctx.fillStyle = '#38bdf8';
    dust.forEach(v => {
      const p = project(v);
      ctx.globalAlpha = 0.12 + 0.3 * Math.max(0, p.z);
      ctx.fillRect(p.x, p.y, 1.5, 1.5);
    });

    ctx.strokeStyle = '#60a5fa';
    links.forEach(([a, b]) => {
      const s = project(a.v), t = project(b.v);
      const m = project([(a.v[0] + b.v[0]) / 2, (a.v[1] + b.v[1]) / 2, (a.v[2] + b.v[2]) / 2], 1.35);
      const active = hover === a || hover === b;
      ctx.globalAlpha = active ? 1 : 0.08 + 0.25 * Math.max(0, (s.z + t.z) / 2);
      ctx.lineWidth = active ? 2 : 1;
      ctx.beginPath();
      ctx.moveTo(s.x, s.y);
      ctx.quadraticCurveTo(m.x, m.y, t.x, t.y);
      ctx.stroke();
    });

    nodes.forEach(node => { node.p = project(node.v); });
    [...nodes].sort((a, b) => a.p.z - b.p.z).forEach(node => {
      const { x, y, z, f } = node.p;
      ctx.globalAlpha = z > 0 ? 1 : 0.35;
      ctx.fillStyle = ctx.shadowColor = riskColor(node.risk);
      ctx.shadowBlur = z > 0 ? 12 : 0;
      ctx.beginPath();
      ctx.arc(x, y, (2 + (node.risk ?? 0) * 5) * f * (node === hover ? 1.7 : 1), 0, 7);
      ctx.fill();
    });
    ctx.shadowBlur = 0;
    ctx.globalAlpha = 1;
  }

  let visible = false;
  const loop = () => {
    frame = 0;
    if (!drag && !hover && !calm) yaw += 0.0025;
    draw();
    run();
  };
  // Aucune image n'est calculée hors écran ou dans un onglet masqué
  const run = () => { if (!frame && visible && !document.hidden) frame = requestAnimationFrame(loop); };
  const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; run(); });

  canvas.onpointerdown = e => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); };
  canvas.onpointerup = () => { drag = null; };
  canvas.onpointerleave = () => { drag = null; hover = null; label.textContent = text; };
  canvas.onpointermove = e => {
    if (drag) {
      yaw += (e.clientX - drag[0]) * 0.008;
      pitch = Math.max(-1.2, Math.min(1.2, pitch - (e.clientY - drag[1]) * 0.008));
      drag = [e.clientX, e.clientY];
      return;
    }
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    hover = nodes.find(k => k.p && k.p.z > 0 && Math.hypot(k.p.x - x, k.p.y - y) < 10) ?? null;
    label.textContent = hover
      ? `${hover.name} · risque ${hover.risk == null ? 'inconnu' : `${Math.round(hover.risk * 100)}%`}` : text;
  };

  draw();
  seen.observe(canvas);
  document.addEventListener('visibilitychange', run);
  return () => { cancelAnimationFrame(frame); seen.disconnect(); document.removeEventListener('visibilitychange', run); };
}
