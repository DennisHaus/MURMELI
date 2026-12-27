;{ // Groundwater, runs inside src/app.js
let mine = null;                 // { head, e, n } of our terrain
const triangles = (head, z, mask, add, step) => {
  const at = MURMELI_AT(head, z), ok = MURMELI_IN(head, mask);
  const W = (head.nx - 1) * head.cell, H = (head.ny - 1) * head.cell;
  const nx = Math.max(2, Math.ceil(W / step));
  const ny = Math.max(2, Math.ceil(H / step)), t = [];
  const p = (i, j) => [W * i / nx, H * j / ny];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const q = [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)];
    if (!q.every(([x, y]) => ok(x, y))) continue;
    for (const k of [0, 1, 2, 0, 2, 3])
      t.push(q[k][0] + add[0], q[k][1] + add[1], at(...q[k]));
  }
  return Float64Array.from(t);
};

// without LV95: the terrain with even ground and made-up weather
function invented(head, z, mask) {
  const at = MURMELI_AT(head, z), ok = MURMELI_IN(head, mask);
  const W = (head.nx - 1) * head.cell, H = (head.ny - 1) * head.cell;
  const dx = Math.max(head.simCell || 0, Math.sqrt(W * H / 9000));
  const nx = Math.max(8, Math.floor(W / dx));
  const ny = Math.max(8, Math.floor(H / dx)), n = nx * ny, fold = 4;
  const s = { nx, ny, dx, E: 0, N: 0, z: new Float64Array(n),
    inside: new Uint8Array(n), cover: new Uint8Array(n),
    thickness: new Float32Array(n).fill(3),
    kLoose: new Float32Array(n).fill(1e-5),
    kRock: new Float32Array(n).fill(1e-7),
    sun: new Float32Array(n).fill(1), springs: [],
    looseName: new Array(n).fill('Loose ground'),
    rockName: new Array(n).fill('Rock'), tracers: [],
    polygon: [[0, 0], [W, 0], [W, H], [0, H]], flight: null,
    missing: [], counts: {}, invented: true };
  let sum = 0, k = 0;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const c = i + j * nx, x = (i + 0.5) * dx, y = (j + 0.5) * dx;
    s.z[c] = at(x, y); s.inside[c] = ok(x, y) ? 1 : 0;
    if (s.inside[c]) { sum += s.z[c]; k++; }
  }
  const fx = nx * fold, fy = ny * fold, f = new Float32Array(fx * fy);
  for (let j = 0; j < fy; j++) for (let i = 0; i < fx; i++)
    f[i + j * fx] = at((i + 0.5) * dx / fold, (j + 0.5) * dx / fold);
  s.fine = { nx: fx, ny: fy, dx: dx / fold, z: f, fold };
  const w = makeWeather();
  w.zp = w.zt = sum / Math.max(1, k);
  return [s, w];
}

async function ready(tell, stop) {
  let last = -1;
  while (!stop()) {
    const r = runs.plan || runs.now;
    if (r && r.ready && (!runs.now || runs.now.ready)) return r;
    const d = r ? Math.round(20 * r.done) : 0;
    if (d !== last) { last = d; tell(d, 20); }
    await MURMELI_WAIT(200);
  }
  return null;
}
const decimal = (d) => {
  const y = +isoOf(d).slice(0, 4), a = dayNumber(y + '-01-01');
  return y + (d - a) / (dayNumber((y + 1) + '-01-01') - a);
};
function states(head) {
  const r = runs.plan || runs.now;
  if (!r || !r.frames.length) return [];
  const from = run.measured - 365.25 * (head.until || 3);
  const now = r.frames.filter((f) => f.day >= from &&
    (state.horizon !== '0' || state.ahead !== 'none' ||
      f.day <= run.measured));
  const zb = Float32Array.from(r.site.z);
  return MURMELI_PICK(now, 1 + (head.count || 12)).map((f) => ({
    t: decimal(f.day), day: f.day, zb,
    h: Float32Array.from(f.depth, (v) => v / 100) }));
}

const API = MURMELI({
  host: () => document.querySelector('.controls'),
  sendText: 'SEND STATES',
  async show(head, z, mask) {
    const keep = mine ? ops.filter((o) => !o.gh) : [];
    const same = mine && mine.key ===
      [head.nx, head.ny, head.cell, head.at].join();
    const W = (head.nx - 1) * head.cell;
    const H = (head.ny - 1) * head.cell;
    let add = [0, 0], real = false;
    if (head.lv) {
      const [e, n] = head.lv;
      const req = { polygon: [[e, n], [e + W, n], [e + W, n + H],
        [e, n + H]], cell: head.simCell || goodCell(W * H) };
      if (same && mine.real) real = true;
      else {
        await load(req);
        real = request === req && site && !site.invented;
      }
      if (real) add = [e - site.E, n - site.N];
    }
    if (!real) {
      ticket++; stopRuns();
      const [s, w] = invented(head, z, mask);
      site = s; weather = w; request = null; parent = null;
      ops = []; state.place = 'hill'; state.cell = s.dx;
      opened(true);
      if (head.lv) API.say('NO SWISS DATA, EVEN GROUND IS USED');
    }
    mine = { key: [head.nx, head.ny, head.cell, head.at].join(),
      real, add };
    ops = same ? keep : [];
    if (real) ops.push({ type: 'mesh', gh: true, triangles:
      triangles(head, z, mask, add, site.fine.dx) });
    for (const p of head.points || []) ops.push({ type: 'intake',
      gh: true, depth: 3, points: [[p[0] + add[0], p[1] + add[1]]] });
    if (ops.length) state.version = 'plan';
    drawWorks(); calculate(true);
  },
  async run(head, tell, stop) {
    const y = +isoOf(run ? run.measured : weather.to).slice(0, 4);
    const want = Math.floor(y - (head.until || 3) - 1);
    if (+state.start > want) {
      state.start = String(Math.max(1976, want)); syncAll();
      calculate(true);
    }
    return (await ready(tell, stop)) ? states(head) : null;
  },
  history: states,
  geometry(head) {
    const r = runs.plan || runs.now, s = r.site;
    const list = states(head || {}), rows = [];
    const Y = yieldOf(r, s.springs.map((_, i) => i));
    const a = Math.max(0, Math.round(list[0].day - r.from));
    const b = Math.min(r.n - 1, Math.round(list.at(-1).day - r.from));
    for (let d = a; d <= b; d++) rows.push([isoOf(r.from + d),
      r.days[d * C + COL.p].toFixed(1),
      r.days[d * C + COL.t].toFixed(1), Y[d].toFixed(1)].join(';'));
    const g = { nx: s.nx, ny: s.ny, dx: s.dx, dy: s.dx,
      ux: [1, 0], uy: [0, 1], unit: 'a', layer: 'table', hd: 0.01,
      kind: mine ? 'gh' : s.invented ? 'local' : 'lv95',
      o: mine ? [-mine.add[0], -mine.add[1]] : [s.E, s.N],
      name: mine ? 'Grasshopper' : state.place,
      info: [s.springs.length + ' springs and intakes, ' +
        (s.invented ? 'even ground and made-up weather (no LV95)'
          : 'Swiss geology and measured weather')] };
    return { head: g, base: Float32Array.from(s.z),
      inside: Float32Array.from(s.inside),
      table: ['date;rain_mm;temperature_C;springs_m3_per_day',
        ...rows] };
  },
});
}
