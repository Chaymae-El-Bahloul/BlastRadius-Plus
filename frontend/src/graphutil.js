import Graph from 'graphology';
import { circleLayout, riskColor } from './graphview.js';

// Construit le graphe graphology attendu par Sigma (mount de graphview.js)
export function buildGraph(ov, colorFn = p => riskColor(p.risk)) {
  const g = new Graph({ type: 'directed' });
  const pos = circleLayout(ov.packages.map(p => p.id));
  ov.packages.forEach(p => g.addNode(p.id, {
    label: p.name, size: 7 + p.risk * 12, color: colorFn(p), ...pos[p.id],
  }));
  ov.links.forEach(l => {
    if (g.hasNode(l.source) && g.hasNode(l.target) && !g.hasEdge(l.source, l.target)) g.addEdge(l.source, l.target);
  });
  return g;
}
