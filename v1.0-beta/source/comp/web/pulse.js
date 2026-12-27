;{ // River Pulse, runs inside src/app.js
let first = true, geo = '', take = null;

// cells beyond the terrain of Grasshopper leave the model
const start0 = start;
start = function (fresh) {
  if (terrain && terrain.murmeli && scene.type === 'terrain') {
    const { head, mask } = terrain.murmeli;
    const ok = MURMELI_IN(head, mask), dx = scene.dx;
    const out = new Uint8Array(scene.nx * scene.ny);
    let any = false;
    for (let j = 0; j < scene.ny; j++)
      for (let i = 0; i < scene.nx; i++)
        if (!ok((i + 0.5) * dx, (j + 0.5) * dx)) {
          out[i + j * scene.nx] = 1; any = true;
        }
    if (any) {
      scene.outside = out;
      const keep = scene.inletCells.filter((c) => !out[c]);
      if (keep.length) scene.inletCells = keep;
    }
  }
  take = null;
  start0(fresh);
};
const state_of = (f) => ({ t: f.stats.time, zb: f.zb, z0: f.z0,
  h: f.h });
const frame0 = worker.onmessage;
worker.onmessage = (e) => {
  frame0(e);
  const f = e.data, T = take;
  if (!T || f.type !== 'frame' || f.session !== session) return;
  const last = T.list[T.list.length - 1];
  if (!last || f.stats.time > last.t + 0.01 * T.every) {
    T.list.push(state_of(f));
    T.tell(T.list.length - 1, T.count);
  }
  if (T.list.length > T.count) {
    take = null;
    worker.postMessage({ type: 'every', value: 0 });
    setRunning(false);
    T.done(T.list);
  }
  worker.postMessage({ type: 'drawn' });
};

MURMELI({
  host: () => document.querySelector('.controls'),
  show(head, z, mask) {
    const key = [head.nx, head.ny, head.cell, head.at].join();
    const mine = geo === key ? ops.filter((o) => !o.gh) : [];
    geo = key;
    loadedGrid = { cols: head.nx, rows: head.ny, cell: head.cell,
      x0: 0, y0: 0, z };
    swiss = null;
    const inlet = head.inlet || (terrain && terrain.murmeli &&
      mine.length ? terrain.inlet : null);
    terrain = { grid: loadedGrid, name: 'Grasshopper', area: null,
      inlet, murmeli: { head, mask } };
    const w = Math.min(head.nx, head.ny) * head.cell;
    const B = head.width || Math.max(0.05 * w, 0.05);
    const Q = head.peak || head.base * 3 || Math.pow(B / 3.5, 2);
    const two = (v) => +v.toPrecision(3);
    if (first) {
      state.cohesion = 0;
      state.d50 = two(Math.min(60, Math.max(0.5,
        30 * Math.pow(B / 30, 0.7))));
    }
    Object.assign(state, {
      peak: two(Q), base: two(head.base || 0.3 * Q),
      flowMode: head.base && !head.peak ? 'constant' : 'pulses',
      inletWidth: two(Math.max(1, B)),
      channelDepth: two(Math.max(0.01, 0.3 * Math.pow(Q, 0.4))),
      duration: head.duration, interval: head.interval,
    });
    if (head.simCell) {
      state.cells = 'custom'; state.cell = head.simCell;
    } else if (first || state.cells === 'custom') {
      state.cells = 'standard';
    }
    first = false;
    const solid = (head.solids || []).map((t) => ({ type: 'mesh',
      mode: 'solid', triangles: t, gh: true }));
    const guard = (head.lines || []).map((p) => ({ height: 0,
      type: 'revetment', width: 3 * head.cell, points: p,
      gh: true }));
    ops = [...mine, ...solid, ...guard];
    useTerrain();
  },
  run(head, tell) {
    const count = head.count || 12;
    const span = (head.until || 3 * state.duration / 3600) * 3600;
    start(false);
    return new Promise((done) => {
      take = { every: span / count, count, list: [], tell, done };
      worker.postMessage({ type: 'every', value: span / count });
      setRunning(true);
    });
  },
  history: (head) => MURMELI_PICK(history, 1 + (head.count || 12))
    .map(state_of),
  geometry() {
    const { nx, ny, dx } = scene, n = nx * ny;
    const inside = new Float32Array(n).fill(1);
    if (scene.outside) for (let c = 0; c < n; c++)
      if (scene.outside[c]) inside[c] = 0;
    const g = { nx, ny, dx, dy: dx, ux: [1, 0], uy: [0, 1],
      unit: 's', layer: 'water', hd: live ? live.hd : 0.01 };
    if (swiss) {
      const f = swiss.result.frame, o = f.toWorld([0, 0]);
      const a = f.toWorld([1, 0]), b = f.toWorld([0, 1]);
      Object.assign(g, { kind: 'lv95', o,
        ux: [a[0] - o[0], a[1] - o[1]],
        uy: [b[0] - o[0], b[1] - o[1]],
        name: swiss.result.info.river.split(' | ')[0] });
    } else if (terrain && terrain.murmeli &&
        scene.type === 'terrain') {
      Object.assign(g, { kind: 'gh', o: [0, 0],
        name: 'Grasshopper' });
    } else {
      Object.assign(g, { kind: 'local', name: state.scene,
        o: terrain && scene.x0 ? [scene.x0, scene.y0] : [0, 0] });
    }
    g.info = ['flow ' + state.base + (state.flowMode === 'constant'
      ? '' : ' to ' + state.peak) + ' m3/s, grain ' + state.d50 +
      ' mm'];
    return { head: g, base: scene.zb, inside };
  },
});
}
