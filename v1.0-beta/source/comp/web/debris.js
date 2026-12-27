;{ // Debris Flow Simulator, runs inside app.js
let mine = null;
// node of the page (row 0 = north) for a cell counted from south
const flip = (c, r) => (r - 1 - Math.floor(c / r)) * r + (c % r);

function states(head) {
  if (!simulationCache.length || !terrainState) return [];
  const T = terrainState, r = T.resolution, n = r * r;
  const back = cacheCursor, p = [0, 0, 0], list = [];
  const z = (h) => { T.toFile(0, h, 0, p); return p[2]; };
  const lo = z(0), up = z(1) - lo;
  const z0 = new Float32Array(n);
  for (let c = 0; c < n; c++)
    z0[c] = lo + up * T.originalHeights[flip(c, r)];
  const all = simulationCache.map((_, k) => k);
  for (const k of MURMELI_PICK(all, 1 + (head.count || 12))) {
    applyCachedFrame(k); updateFlowDepth();
    const zb = new Float32Array(n), h = new Float32Array(n);
    for (let c = 0; c < n; c++) {
      const q = flip(c, r);
      zb[c] = lo + up * T.heights[q];
      const x = (q % r / (r - 1) - 0.5) * T.sizeX;
      const y = (Math.floor(q / r) / (r - 1) - 0.5) * T.sizeZ;
      sampleFlowDepth(x, y); h[c] = up * flow.value;
    }
    list.push({ t: simulationCache[k].simulationTime, zb, z0, h });
  }
  applyCachedFrame(Math.max(0, back));
  return list;
}

MURMELI({
  host: () => document.querySelector('.controls'),
  show(head, z, mask) {
    const n = z.length, pos = new Float32Array(3 * n), ix = [];
    for (let c = 0; c < n; c++) {
      pos[3 * c] = (c % head.nx) * head.cell;
      pos[3 * c + 1] = Math.floor(c / head.nx) * head.cell;
      pos[3 * c + 2] = z[c];
    }
    for (let j = 0; j < head.ny - 1; j++)
      for (let i = 0; i < head.nx - 1; i++) {
        const a = i + j * head.nx, b = a + head.nx;
        ix.push(a, a + 1, b, a + 1, b + 1, b);
      }
    Object.assign(params, { importUnits: 'm', modelScale: 1,
      depthScale: 1, verticalExaggeration: 1, rotationX: 0,
      rotationY: 0, rotationZ: 0 });
    if (head.volume) params.sourceVolume = head.volume;
    syncInterface();
    mine = { head, mask };
    useTerrainModel({ positions: pos, index: Uint32Array.from(ix),
      isCloud: false }, 'TERRAIN FROM GRASSHOPPER');
    const W = (head.nx - 1) * head.cell;
    const H = (head.ny - 1) * head.cell;
    const v = ([x, y]) => new THREE.Vector2(x - W / 2, H / 2 - y);
    if (head.start) {
      source.polygon = head.start.map(v);
      source.center.copy(polygonCentroid(source.polygon));
      params.sourceArea = Math.max(1, polygonArea(source.polygon));
    } else if (head.inlet) {
      source.polygon = null; source.center.copy(v(head.inlet));
    }
    resetSimulation();
  },
  async run(head, tell, stop) {
    const end = head.until || 900, count = head.count || 12;
    resetSimulation(); startSimulation();
    let last = -1;
    while (params.running && simulationTime < end && !stop()) {
      const t0 = performance.now();
      while (params.running && simulationTime < end &&
          performance.now() - t0 < 60) {
        updatePhysics(PHYSICS_STEP);
        cacheAccumulator += PHYSICS_STEP;
        captureSimulationFrame();
      }
      const k = head.until ? Math.min(count,
        Math.floor(count * simulationTime / end)) :
        Math.floor(simulationTime / 10);
      if (k !== last) { last = k; tell(k, head.until ? count : k); }
      await MURMELI_WAIT(0);
    }
    if (stop()) return null;
    if (params.running) { pauseSimulation();
      captureSimulationFrame(true); }
    return states(head);
  },
  history: states,
  geometry() {
    const T = terrainState, r = T.resolution, n = r * r;
    const dx = T.sizeX / (r - 1), dy = T.sizeZ / (r - 1);
    const p = [0, 0, 0], base = new Float32Array(n);
    T.toFile(-T.sizeX / 2, 0, T.sizeZ / 2, p);
    const o = [p[0] - dx / 2, p[1] - dy / 2], lo = p[2];
    T.toFile(0, 1, 0, p);
    for (let c = 0; c < n; c++)
      base[c] = lo + (p[2] - lo) * T.originalHeights[flip(c, r)];
    const inside = new Float32Array(n).fill(1);
    if (mine && terrainModel) {
      const ok = MURMELI_IN(mine.head, mine.mask);
      for (let c = 0; c < n; c++) inside[c] = ok(o[0] + (c % r + 0.5)
        * dx, o[1] + (Math.floor(c / r) + 0.5) * dy) ? 1 : 0;
    }
    return { head: { nx: r, ny: r, dx, dy, o, ux: [1, 0], uy: [0, 1],
      kind: mine && T.sourceType === 'imported' ? 'gh' : 'local',
      unit: 'sec', layer: 'debris', hd: 0.02, name: 'debris flow',
      info: ['released ' + Math.round(params.sourceVolume) +
        ' m3, material: ' + params.materialPreset] },
      base, inside };
  },
});
}
