// added by MURMELI: the terrain has to be there before the page
globalThis.murmeliModel = async (own) => {
  const at = (p) => new URL('./_murmeli/' + p,
    location.origin + location.pathname);
  const st = document.getElementById('status');
  let buf = null;
  while (!buf) {
    st.textContent = 'Waiting for a terrain from Grasshopper';
    const r = await fetch(at('scene?rev=0&job=0'),
      { cache: 'no-store' });
    if (r.status === 200) buf = await r.arrayBuffer();
    else await new Promise((k) => setTimeout(k, 700));
  }
  const n = new DataView(buf).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(
    new Uint8Array(buf, 4, n)));
  const num = new Float32Array(buf, 4 + n);
  globalThis.murmeliHead = head;
  const { nx, ny, cell } = head, W = nx * cell, H = ny * cell;
  const z0 = new Float32Array(nx * ny);          // north first
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const k = i + (ny - 1 - j) * nx;
    z0[i + j * nx] = num[nx * ny + k] > 0.5 ? num[k] : NaN;
  }
  // cell: 0.5 m steps where the terrain is large enough
  let c = head.simCell || Math.max(cell, Math.max(W, H) / 1000);
  if (Math.min(W, H) / c >= 72) c = Math.max(0.5,
    Math.ceil(c * 2) / 2);
  c = Math.min(c, Math.min(W, H) / 72);
  const w = Math.floor(W / c / 8) * 8, h = Math.floor(H / c / 8) * 8;
  const x0 = -cell / 2, y1 = H - cell / 2;
  const grid = { kind: 'grid', x0, y1, cx: cell, cy: cell, w: nx,
    h: ny, z: z0 };
  const z = own.onGrid(grid, x0, y1, c, w, h);
  const frame = { x0, x1: x0 + w * c, y1, y0: y1 - h * c };
  const outside = new Uint8Array(w * h);
  let sum = 0, k = 0;
  for (const v of z) if (v === v) { sum += v; k++; }
  for (let i = 0; i < z.length; i++) if (z[i] !== z[i]) {
    z[i] = sum / k; outside[i] = 1;
  }
  const open = z.map((v, i) => outside[i] ? Infinity : v);
  const line = own.findWay(open, frame, c, w, h, head.inlet,
    head.outlet);
  const q = Math.max(0.05, head.base || 5);
  const width = head.width ? Math.max(3 * c, head.width) :
    Math.max(3 * c, Math.min(200, Math.round(8 * Math.sqrt(q))));
  return {
    id: 'own', murmeli: true, river: 'River',
    title: 'Your<br>terrain', subtitle: 'From Grasshopper',
    origin: head.lv || [0, 0], frame, cell: c, z, outside,
    local: !head.lv, upper: null, old: null, lake: null, rings: [],
    lower: { line, q, slope: 0.005 }, base: [line], water: [],
    places: [], minor: [], major: [],
    defaults: { width, erosion: Math.max(0.2, Math.min(2,
      Math.round(width / 3) / 10)), downhill: 0.5, arms: 0,
      bedload: Math.round(500 * q) },
    ranges: { width: [Math.ceil(2 * c), Math.max(20,
      Math.round(width * 3)), 1], erosion: [0.1, 4, 0.1],
      bedload: [0, Math.max(5000, Math.round(3000 * q)), 100] },
    views: [['Whole', [frame.x0, frame.x1, frame.y0, frame.y1]]],
    note: 'Terrain from Grasshopper, ' + (+c.toFixed(2)) +
      ' m to a cell.',
  };
};
