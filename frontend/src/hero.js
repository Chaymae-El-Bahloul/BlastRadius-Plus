// Hero : graphe de dépendances ILLUSTRATIF (nœuds et liens générés, aucune donnée réelle) dessiné en Canvas.
import './hero.css';

const CYAN = '#22d3ee', BLUE = '#3b82f6', VIOLET = '#8b5cf6', MAGENTA = '#ec4899', TEAL = '#2dd4bf';
const STEP = 0.62, HOLD = 1.6, FADE = 1.2;   // secondes : un rang de propagation, maintien, extinction

const fr = n => n.toLocaleString('fr-FR');

export function heroMarkup(ref) {
  const stat = (v, l) => `<li><b>${v}</b><span>${l}</span></li>`;
  return `
  <section class="hero" aria-labelledby="hero-title">
    <canvas class="hero-canvas" role="img" aria-label="Illustration : un réseau de dépendances où un risque se propage d'un nœud vers ceux qui en dépendent"></canvas>
    <div class="hero-copy">
      <p class="hero-kicker"><i></i>Dependency risk intelligence · Big Data</p>
      <h2 id="hero-title">BlastRadius<span>+</span></h2>
      <p class="hero-tagline">Understand dependency risk.<br><em>Reveal critical paths.</em> Prioritize security.</p>
      <p class="hero-text">Un échantillon de l'écosystème npm modélisé en graphe : simulez la propagation d'une compromission et comparez quatre façons de choisir quoi auditer en premier.</p>
      <div class="hero-actions"><a class="hero-btn primary" href="#search">Explorer le graphe</a><a class="hero-btn" href="#cascade">Lancer une simulation</a></div>
      ${ref ? `<ul class="hero-stats">${stat(fr(ref.nodes), 'nœuds du graphe')}${stat(fr(ref.edges), 'relations de dépendance')}${stat(ref.strategies, 'stratégies')}${stat(ref.runs, 'répétitions de simulation')}</ul>` : ''}
    </div>
    <p class="hero-note"><i style="--c:${MAGENTA}"></i>propagation du risque<i style="--c:${CYAN}"></i>dépendances<span>Illustration : ce réseau ne représente pas les données.</span></p>
    <div class="hero-tip" hidden></div>
  </section>`;
}

// Générateur pseudo-aléatoire à graine fixe : la même composition à chaque visite
const random = seed => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

function build(count) {
  const rnd = random(20261222);
  const hubs = [[0.5, 0.48], [0.22, 0.24], [0.78, 0.22], [0.8, 0.74], [0.25, 0.77]];
  const nodes = hubs.map(([x, y], i) => ({ x, y, z: i ? 0.82 : 1, r: i ? 8.5 : 14, hub: true, parent: null }));
  while (nodes.length < count) {
    let x, y, tries = 0;
    do {                                   // répartition dans une ellipse, sans superposition
      const a = rnd() * Math.PI * 2, d = Math.sqrt(rnd());
      x = 0.5 + Math.cos(a) * d * 0.52; y = 0.5 + Math.sin(a) * d * 0.5;
    } while (tries++ < 30 && nodes.some(n => Math.hypot(n.x - x, n.y - y) < 0.55 / Math.sqrt(count)));
    const layer = rnd();
    const z = layer < 0.3 ? 0.42 : layer < 0.72 ? 0.68 : 0.95;
    nodes.push({ x, y, z, r: 1.6 + z * 2.4 + rnd() * rnd() * 3.5 });
  }
  const edges = [], dependents = nodes.map(() => []);
  const link = (dep, dependant) => {       // le risque remonte de dep vers dependant
    if (dep === dependant || dependents[dep].includes(dependant) || dependents[dependant].includes(dep)) return;
    dependents[dep].push(dependant);
    const k = edges.length;
    edges.push({ a: dep, b: dependant, bend: (rnd() - 0.5) * 0.22, color: [CYAN, BLUE, VIOLET, TEAL][k % 4], phase: rnd(), speed: 0.12 + rnd() * 0.16 });
  };
  for (let i = 1; i < hubs.length; i++) link(0, i);
  for (let i = hubs.length; i < nodes.length; i++) {
    // parent : un nœud déjà placé, proche ; les hubs attirent davantage
    const near = nodes.slice(0, i).map((n, j) => ({ j, d: Math.hypot(n.x - nodes[i].x, n.y - nodes[i].y) * (n.hub ? 0.55 : 1) }))
      .sort((p, q) => p.d - q.d);
    link(near[0].j, i);
    if (rnd() < 0.3) link(near[1].j, i);
  }
  nodes.forEach(n => { n.born = 0.15 + Math.hypot(n.x - 0.5, n.y - 0.5) * 1.9 + rnd() * 0.25; n.drift = rnd() * 6.28; });
  return { nodes, edges, dependents };
}

// Halo pré-dessiné une seule fois par couleur (beaucoup moins coûteux que shadowBlur)
function sprite(color) {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, color + 'ff'); g.addColorStop(0.18, color + 'aa'); g.addColorStop(0.5, color + '26'); g.addColorStop(1, color + '00');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  return c;
}

export function mountHero(el) {
  const canvas = el.querySelector('canvas'), ctx = canvas.getContext('2d'), tip = el.querySelector('.hero-tip');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const narrow = () => el.clientWidth < 860;
  const weak = (navigator.hardwareConcurrency || 8) <= 4;
  const glow = Object.fromEntries([CYAN, BLUE, VIOLET, MAGENTA, TEAL].map(c => [c, sprite(c)]));

  let graph, W = 0, H = 0, box, frame = 0, visible = false, time = 0, last = 0;
  let wave, turn = 0, hover = -1, hoverSet = null;
  const mouse = { x: 0, y: 0, tx: 0, ty: 0 };

  // Rang de propagation depuis une origine (parcours en largeur vers les dépendants)
  function reach(origin) {
    const depth = new Map([[origin, 0]]);
    for (const [n, d] of depth) graph.dependents[n].forEach(m => { if (!depth.has(m)) depth.set(m, d + 1); });
    return depth;
  }
  function startWave(origin, at) {
    const depth = reach(origin);
    wave = { origin, depth, at, end: Math.max(...depth.values()) * STEP + HOLD + FADE };
  }

  function resize() {
    const w = el.clientWidth, h = el.clientHeight;
    if (!w || !h || (w === W && h === H)) return;
    W = w; H = h;
    const dpr = Math.min(window.devicePixelRatio || 1, narrow() || weak ? 1.5 : 2);
    canvas.width = W * dpr; canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const count = narrow() ? 46 : weak ? 70 : 118;
    if (!graph || graph.nodes.length !== count) {
      graph = build(count); hover = -1;
      startWave(1, calm ? -100 : 3);
    }
    const copy = el.querySelector('.hero-copy');
    box = narrow()
      ? { x: 14, y: copy.offsetTop + copy.offsetHeight + 6, w: W - 28, h: Math.max(160, H - copy.offsetTop - copy.offsetHeight - 76) }
      : { x: W * 0.42, y: 34, w: W * 0.55, h: H - 100 };
    draw();
  }

  function place(n) {
    const bob = calm ? 0 : Math.sin(time * 0.5 + n.drift) * 4 * n.z;
    n.sx = box.x + n.x * box.w + mouse.x * (n.z - 0.6) * 46 + bob * 0.6;
    n.sy = box.y + n.y * box.h + mouse.y * (n.z - 0.6) * 34 + bob;
  }

  const ease = t => (t <= 0 ? 0 : t >= 1 ? 1 : 1 - (1 - t) ** 3);
  const bezier = (p, q, r, t) => (1 - t) * (1 - t) * p + 2 * (1 - t) * t * q + t * t * r;

  // Intensité magenta d'un nœud à l'instant présent (0 à 1)
  function risk(i) {
    const d = wave.depth.get(i);
    if (d === undefined) return 0;
    const t = time - wave.at;
    return ease((t - d * STEP) / 0.3) * (1 - ease((t - (wave.end - FADE)) / FADE));
  }

  function halo(color, x, y, r, alpha) {
    ctx.globalAlpha = alpha;
    ctx.drawImage(glow[color], x - r, y - r, r * 2, r * 2);
  }

  function draw() {
    if (!graph) return;
    const intro = calm ? 100 : time;
    const { nodes, edges } = graph;
    nodes.forEach(place);
    ctx.clearRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'lighter';
    halo(BLUE, box.x + box.w * 0.5 + mouse.x * 12, box.y + box.h * 0.48, box.w * 0.55, 0.16);
    halo(VIOLET, box.x + box.w * 0.8 - mouse.x * 18, box.y + box.h * 0.2, box.w * 0.34, 0.14);

    const dim = i => (hoverSet && !hoverSet.has(i) ? 0.18 : 1);
    edges.forEach(e => {
      const a = nodes[e.a], b = nodes[e.b];
      const grow = ease((intro - Math.max(a.born, b.born)) / 0.8);
      if (!grow) return;
      const z = Math.min(a.z, b.z);
      const mx = (a.sx + b.sx) / 2 - (b.sy - a.sy) * e.bend, my = (a.sy + b.sy) / 2 + (b.sx - a.sx) * e.bend;
      const hot = Math.min(risk(e.a), risk(e.b));
      const lit = hoverSet && hoverSet.has(e.a) && hoverSet.has(e.b);
      // tracé progressif (sous-courbe de De Casteljau)
      const cx = a.sx + (mx - a.sx) * grow, cy = a.sy + (my - a.sy) * grow;
      const ex = bezier(a.sx, mx, b.sx, grow), ey = bezier(a.sy, my, b.sy, grow);
      ctx.beginPath(); ctx.moveTo(a.sx, a.sy); ctx.quadraticCurveTo(cx, cy, ex, ey);
      ctx.strokeStyle = e.color; ctx.lineWidth = lit ? 2 : z;
      ctx.globalAlpha = (lit ? 0.95 : 0.1 + z * 0.24) * Math.min(dim(e.a), dim(e.b));
      ctx.stroke();
      if (hot > 0.02) { ctx.strokeStyle = MAGENTA; ctx.lineWidth = 2.2 * z; ctx.globalAlpha = hot * 0.85; ctx.stroke(); }
      if (!calm && grow === 1 && z > 0.5) {          // impulsion lumineuse dépendance -> dépendant
        const t = (time * e.speed * (hot > 0.3 ? 3 : 1) + e.phase) % 1;
        halo(hot > 0.3 ? MAGENTA : e.color, bezier(a.sx, mx, b.sx, t), bezier(a.sy, my, b.sy, t),
          4 + z * 5, Math.sin(t * Math.PI) * Math.min(dim(e.a), dim(e.b)));
      }
    });

    // arrivée de la propagation : une onde autour de chaque nœud touché
    const order = nodes.map((_, i) => i).sort((i, j) => nodes[i].z - nodes[j].z);
    order.forEach(i => {
      const n = nodes[i];
      const born = ease((intro - n.born) / 0.5);
      if (!born) return;
      const hot = risk(i), color = hot > 0.35 ? MAGENTA : n.hub ? CYAN : [BLUE, VIOLET, CYAN, TEAL][i % 4];
      const r = n.r * born * (1 + hot * 0.25) * (i === hover ? 1.5 : 1);
      halo(color, n.sx, n.sy, r * (n.hub ? 5 : 4), (0.25 + n.z * 0.45 + hot * 0.3) * born * dim(i));
      ctx.globalCompositeOperation = 'source-over';
      ctx.globalAlpha = born * dim(i) * (0.4 + n.z * 0.6);
      ctx.beginPath(); ctx.arc(n.sx, n.sy, r, 0, 7); ctx.fillStyle = color; ctx.fill();
      ctx.beginPath(); ctx.arc(n.sx - r * 0.25, n.sy - r * 0.25, r * 0.42, 0, 7); ctx.fillStyle = '#f0fbff'; ctx.fill();
      if (n.hub) {                          // nœud critique : anneaux en rotation
        ctx.strokeStyle = color; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.arc(n.sx, n.sy, r + 6, time * 0.7 + i, time * 0.7 + i + 4.1); ctx.stroke();
        ctx.globalAlpha *= 0.45;
        ctx.beginPath(); ctx.arc(n.sx, n.sy, r + 11, -time * 0.45, -time * 0.45 + 2.3); ctx.stroke();
      }
      ctx.globalCompositeOperation = 'lighter';
      const since = time - wave.at - (wave.depth.get(i) ?? -99) * STEP;
      if (!calm && wave.depth.has(i) && since > 0 && since < 1) {
        ctx.globalAlpha = (1 - since) * 0.8; ctx.strokeStyle = MAGENTA; ctx.lineWidth = 2 * (1 - since);
        ctx.beginPath(); ctx.arc(n.sx, n.sy, r + since * (n.hub ? 70 : 30), 0, 7); ctx.stroke();
      }
    });
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;
  }

  function loop(now) {
    frame = 0;
    time += Math.min(0.05, last ? (now - last) / 1000 : 0.016);
    last = now;
    mouse.x += (mouse.tx - mouse.x) * 0.05; mouse.y += (mouse.ty - mouse.y) * 0.05;
    if (time - wave.at > wave.end) startWave([0, 2, 4, 3, 1][turn++ % 5], time + 0.7);
    draw();
    run();
  }
  // Animation seulement si le Hero est visible, l'onglet actif et les animations autorisées
  function run() {
    if (!frame && visible && !document.hidden && !calm) frame = requestAnimationFrame(loop);
    else if (!visible || document.hidden) last = 0;
  }

  function pick(e) {
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    let best = -1, dist = e.pointerType === 'touch' ? 26 : 16;
    graph.nodes.forEach((n, i) => { const d = Math.hypot(n.sx - x, n.sy - y) - n.r; if (d < dist) { dist = d; best = i; } });
    return best;
  }
  function focus(i) {
    hover = i;
    hoverSet = i < 0 ? null : new Set(reach(i).keys());
    canvas.style.cursor = i < 0 ? 'default' : 'pointer';
    tip.hidden = i < 0;
    if (i >= 0) {
      const n = hoverSet.size - 1;
      tip.textContent = `Nœud illustratif · ${n} dépendant${n > 1 ? 's' : ''} dans ce schéma · cliquer pour propager`;
      tip.style.left = `${Math.min(W - 130, Math.max(130, graph.nodes[i].sx))}px`;
      tip.style.top = `${Math.max(12, graph.nodes[i].sy - 46)}px`;
    }
    if (calm) draw();
  }
  el.onpointermove = e => {
    if (e.pointerType !== 'touch') {
      mouse.tx = calm ? 0 : (e.clientX / innerWidth - 0.5) * 2;
      mouse.ty = calm ? 0 : (e.clientY / innerHeight - 0.5) * 2;
      focus(e.target === canvas ? pick(e) : -1);
    }
  };
  el.onpointerleave = () => { mouse.tx = mouse.ty = 0; focus(-1); };
  canvas.onclick = e => {
    const i = pick(e);
    focus(i);
    if (i < 0) return;
    startWave(i, calm ? time - 50 : time);
    if (calm) { wave.at = time - (wave.end - FADE - 0.1); draw(); }
  };

  const seen = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; run(); });
  const sized = new ResizeObserver(resize);
  seen.observe(el); sized.observe(el);
  document.addEventListener('visibilitychange', run);
  resize();
  if (calm && graph) { wave.at = time - (wave.end - FADE - 0.1); draw(); }   // image fixe lisible

  return () => {
    cancelAnimationFrame(frame); seen.disconnect(); sized.disconnect();
    document.removeEventListener('visibilitychange', run);
  };
}
