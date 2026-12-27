;{ // Rainwater Retention Simulator, runs inside app.js
let mine = null, table = [];
function states(head) {
  if (!terrainState) return [];
  const end = head.until || 100, n = head.count || 12, list = [];
  table = [];
  for (let k = 0; k <= n; k++) {
    const mm = end * k / n, r = calculateRetentionForRainfall(mm);
    list.push({ t: mm, zb: terrainState.heights,
      h: r.waterDepth.slice() });
    table.push([mm.toFixed(1), r.retainedVolumeM3.toFixed(2),
      r.runoffVolumeM3.toFixed(2)].join(';'));
  }
  displayedRainfall = end;
  renderResult(calculateRetentionForRainfall(end));
  return list;
}
MURMELI({
  host: () => document.querySelector('.controls'),
  sendText: 'SEND RAIN STEPS',
  show(head, z, mask) {
    const v = Float32Array.from(z);
    for (let c = 0; c < v.length; c++) if (mask[c] < 0.5) v[c] = NaN;
    rawTriangles = null;
    rawRasterTerrain = makeRasterSource({ values: v,
      gridWidth: head.nx, gridHeight: head.ny, minX: 0, minZ: 0,
      widthM: head.nx * head.cell, depthM: head.ny * head.cell });
    currentTerrainName = 'GRASSHOPPER';
    mine = { head, mask };
    buildImportedRasterTerrain();
  },
  run: async (head) => states(head),
  history: states,
  geometry() {
    const T = terrainState, r = T.resolution, n = r * r;
    const inside = new Float32Array(n).fill(1);
    const own = mine && currentTerrainName === 'GRASSHOPPER';
    const o = own ? [-mine.head.cell / 2, -mine.head.cell / 2]
      : [0, 0];
    if (own) {
      const ok = MURMELI_IN(mine.head, mine.mask);
      for (let c = 0; c < n; c++) inside[c] = ok(o[0] + (c % r + 0.5)
        * T.cellWidthM, o[1] + (Math.floor(c / r) + 0.5) *
        T.cellDepthM) ? 1 : 0;
    }
    return { head: { nx: r, ny: r, dx: T.cellWidthM,
      dy: T.cellDepthM, o, ux: [1, 0], uy: [0, 1],
      kind: own ? 'gh' : 'local', unit: 'mm', layer: 'water',
      hd: 0.005, name: 'rainwater', info: [
        T.basinDefinitions.length + ' basins'] },
      base: T.heights, inside,
      table: ['rain_mm;retained_m3;runoff_m3', ...table] };
  },
});
}
