;{ // Released Rivers, runs inside app.js
const h0 = globalThis.murmeliHead;
const south = (a, w, h) => {
  const o = new Float32Array(w * h);
  for (let j = 0; j < h; j++)
    o.set(a.subarray((h - 1 - j) * w, (h - j) * w), j * w);
  return o;
};
const wait = async () => {
  while (!terrain) await MURMELI_WAIT(200);
};
function state_at(t) {
  show(t); syncGround(year / STEP_YEARS);
  const w = terrain.w, h = terrain.h, s = river.states[year /
    STEP_YEARS], G = river.ground, wet = new Float32Array(w * h);
  const lines = [[s.b, s.zb, s.width, river.depth[1]]];
  if (s.a.length) lines.push([s.a, s.za, s.width * river.k,
    river.depth[0]]);
  for (const [p, z, wide, deep] of lines) {
    const r = wide / 2, k = Math.ceil(r / CELL);
    for (let i = 0; i + 3 < p.length; i += 2) {
      const L = Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]);
      const m = Math.max(1, Math.ceil(L / (0.7 * CELL)));
      for (let q = 0; q < m; q++) {
        const u = q / m, x = p[i] + (p[i + 2] - p[i]) * u;
        const y = p[i + 1] + (p[i + 3] - p[i + 1]) * u;
        const top = z[i / 2] + (z[i / 2 + 1] - z[i / 2]) * u + deep;
        for (let b = -k; b <= k; b++) for (let a = -k; a <= k; a++) {
          if (Math.hypot(a, b) * CELL > r) continue;
          const c = G.cell(x + a * CELL, y + b * CELL);
          if (c >= 0) wet[c] = Math.max(wet[c], top - heights[c]);
        }
      }
    }
  }
  return { t: year, zb: south(heights, w, h),
    z0: south(G.start, w, h), h: south(wet, w, h) };
}

MURMELI({
  pad: '16px',
  host: () => document.querySelector('.panels'),
  sendText: 'SEND COURSES',
  async show(head) {
    // this page is built around one terrain: load it anew
    if (!h0 || head.rev !== h0.rev) {
      location.href = location.origin + location.pathname +
        '?place=own&rev=' + head.rev;
      return;
    }
    await wait();
    for (const l of head.lines || []) drawn.borders.push(l);
    if ((head.lines || []).length) wallsChanged();
  },
  async run(head, tell, stop) {
    await wait();
    const end = Math.min(LAST_YEAR, head.until || 300);
    const n = Math.min(head.count || 12,
      Math.floor(end / STEP_YEARS));
    play(false);
    change(() => { startOver(true); river.setHeld(false, 0); });
    const list = [];
    for (let k = 0; k <= n; k++) {
      if (stop()) return null;
      list.push(state_at(end * k / n)); tell(k, n);
      await MURMELI_WAIT(0);
    }
    news();
    return list;
  },
  async history(head) {
    await wait();
    const end = year, n = Math.min(head.count || 12,
      Math.max(1, Math.floor(end / STEP_YEARS))), list = [];
    for (let k = 0; k <= n; k++) list.push(state_at(end * k / n));
    show(end);
    return list;
  },
  geometry() {
    const w = terrain.w, h = terrain.h, own = site.murmeli;
    const o = own ? [FRAME.x0, FRAME.y0] :
      [FRAME.x0 + site.origin[0], FRAME.y0 + site.origin[1]];
    const inside = new Float32Array(w * h).fill(1);
    if (site.outside) for (let c = 0; c < w * h; c++)
      if (site.outside[c]) inside[c] = 0;
    return { head: { nx: w, ny: h, dx: CELL, dy: CELL, o, ux: [1, 0],
      uy: [0, 1], kind: own ? 'gh' : site.local ? 'local' : 'lv95',
      unit: 'a', layer: 'water', hd: 0.05, name: NAME,
      info: ['river ' + river.p.width + ' m wide, erosion ' +
        river.p.erosion + ', free from year 0'] },
      base: south(Float32Array.from(raw.z), w, h),
      inside: south(inside, w, h) };
  },
});
}
