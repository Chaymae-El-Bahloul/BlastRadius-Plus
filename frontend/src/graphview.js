import Sigma from "sigma";
import Graph from "graphology";

export const COLORS = {
  healthy: "#22c55e",
  compromised: "#ef4444",
  audited: "#3b82f6",
  center: "#f59e0b",
  dependency: "#a78bfa",
  dependent: "#38bdf8",
};

// Seuils de risque (score entre 0 et 1)
export const HIGH = 0.45;
export const MID = 0.3;
export const riskColor = (r) => (r >= HIGH ? "#ef4444" : r >= MID ? "#8b5cf6" : "#38bdf8");
export const riskLabel = (r) => (r >= HIGH ? "Élevé" : r >= MID ? "Moyen" : "Faible");

const PATHS = {
  layers: '<path d="M12 3 3 8l9 5 9-5-9-5Z"/><path d="m3 13 9 5 9-5"/>',
  nodes: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="m7.5 8 3 8m6-8-3 8M8.5 6h7"/>',
  alert: '<path d="M12 3 2 20h20L12 3Z"/><path d="M12 10v4m0 3h.01"/>',
  shield: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6l-8-3Z"/><path d="m9 12 2 2 4-4"/>',
  home: '<path d="M3 11 12 3l9 8v10h-6v-6H9v6H3V11Z"/>',
  play: '<path d="m7 4 13 8-13 8V4Z"/>',
  bars: '<path d="M5 20V10m7 10V4m7 16v-7"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14-4L4 9m0-5v5h5M4 13a8 8 0 0 0 14 4l2-2m0 5v-5h-5"/>',
  check: '<path d="m5 12 4 4 10-10"/>',
};
export const icon = (name, size = 20) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${PATHS[name]}</svg>`;

// Place les nœuds sur un cercle (positions obligatoires pour Sigma)
export function circleLayout(ids) {
  const pos = {};
  ids.forEach((id, i) => {
    const a = (2 * Math.PI * i) / ids.length;
    pos[id] = { x: Math.cos(a), y: Math.sin(a) };
  });
  return pos;
}

export function mount(container, graph) {
  const light = document.documentElement.dataset.theme === "light";
  graph.forEachEdge((e) => graph.setEdgeAttribute(e, "color", light ? "#9db0d8" : "#33406b"));
  // Garantit une taille visible au conteneur (sinon Sigma plante)
  if (container && container.clientHeight < 50) {
    container.style.minHeight = "330px";
    container.style.width = container.style.width || "100%";
  }
  return new Sigma(graph, container, {
    allowInvalidContainer: true,
    labelRenderedSizeThreshold: 0, // affiche le nom de tous les nœuds
    labelDensity: 1,
    renderEdgeLabels: false,
    labelColor: { color: light ? "#1e2a4d" : "#cbd5e1" },
    labelSize: 13,
  });
}

// ---- mountGraph : accepte un Graph graphology OU des données brutes ----
const isGraph = (x) => x && typeof x.forEachEdge === "function";
const nid = (n) => String(typeof n === "object" ? (n.id ?? n.name ?? n.package ?? n.key) : n);

function buildGraph(data) {
  if (isGraph(data)) return data;
  const g = new Graph({ multi: false, type: "directed" });
  let nodes = data?.nodes ?? (Array.isArray(data) ? data : []);
  let edges = data?.edges ?? data?.links ?? [];
  if (!Array.isArray(nodes)) nodes = Object.entries(nodes).map(([id, v]) => ({ id, ...(typeof v === "object" ? v : {}) }));
  const pos = circleLayout(nodes.map(nid));
  nodes.forEach((n) => {
    const id = nid(n), o = typeof n === "object" ? n : {};
    if (g.hasNode(id)) return;
    const r = Number(o.risk ?? o.score ?? 0);
    g.addNode(id, {
      label: o.label ?? o.name ?? id,
      x: o.x ?? pos[id].x, y: o.y ?? pos[id].y,
      size: o.size ?? 6,
      color: o.color ?? (o.state ? COLORS[o.state] : null) ?? riskColor(r),
    });
  });
  edges.forEach((e) => {
    const s = String(Array.isArray(e) ? e[0] : e.source ?? e.from ?? e.src);
    const t = String(Array.isArray(e) ? e[1] : e.target ?? e.to ?? e.dst);
    if (g.hasNode(s) && g.hasNode(t) && !g.hasEdge(s, t)) g.addEdge(s, t);
  });
  return g;
}

export function mountGraph(container, data, ...rest) {
  if (!(container instanceof Element) && data instanceof Element) [container, data] = [data, container];
  if (typeof container === "string") container = document.querySelector(container);
  const g = buildGraph(data && !isGraph(data) && !data.nodes && !Array.isArray(data) && rest[0] ? { nodes: data, edges: rest[0] } : data);
  const s = mount(container, g);
  const cam = s.getCamera();
  s.zoomIn = () => cam.animatedZoom({ duration: 200 });
  s.zoomOut = () => cam.animatedUnzoom({ duration: 200 });
  s.reset = () => cam.animatedReset({ duration: 200 });
  s.graph = g;
  return s;
}
