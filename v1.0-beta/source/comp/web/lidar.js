;(() => { // Swiss LiDAR Viewer, runs after hydro.js
let mine = null;
const id = (k) => document.getElementById(k);
async function analyse() {
  const H = window.swissHydro;
  while (H.state.busy) await MURMELI_WAIT(200);
  if (mine) id('hydro-area').value = 'model';
  const m = id('hydro-model-margin');
  if (m && mine) m.value = m.options ? m.options[0].value : 0;
  H.state.res = null;
  await H.analyse();
  if (!H.state.res) throw new Error((id('hydro-info') || {})
    .textContent || 'The water analysis did not work');
  return states();
}
function states() {
  const S = window.swissHydro.state;
  if (!S.res) return [];
  const g = S.grid, h = Float32Array.from(S.res.depth);
  for (let c = 0; c < h.length; c++) if (!(h[c] > 0)) h[c] = 0;
  return [{ t: 0, zb: g.terrain, h }];
}
MURMELI({
  pad: '16px',
  host: () => id('dock-left'),
  sendText: 'SEND PONDS',
  async show(head, z, mask) {
    if (!head.lv) throw new Error('This viewer needs LV95');
    const r = ['ncols ' + head.nx, 'nrows ' + head.ny,
      'xllcenter ' + head.lv[0], 'yllcenter ' + head.lv[1],
      'cellsize ' + head.cell, 'nodata_value -9999'];
    for (let j = head.ny - 1; j >= 0; j--) {
      const l = [];
      for (let i = 0; i < head.nx; i++) {
        const c = i + j * head.nx;
        l.push(mask[c] > 0.5 ? z[c].toFixed(3) : -9999);
      }
      r.push(l.join(' '));
    }
    mine = head;
    const mode = id('design-mode');
    if (mode) mode.value = 'replace';
    if (id('design-use')) id('design-use').checked = true;
    if (id('design-unit')) id('design-unit').value = '1';
    await window.swissDesign._test.load(new File([r.join('\n')],
      'Grasshopper.asc'));
  },
  run: analyse,
  history: states,
  geometry() {
    const S = window.swissHydro.state, g = S.grid;
    const o = [g.E0 - g.cell / 2, g.N0 - g.cell / 2];
    const base = Float32Array.from(g.terrain, (v) => v === v ? v : 0);
    return { head: { nx: g.nx, ny: g.ny, dx: g.cell, dy: g.cell,
      kind: mine ? 'gh' : 'lv95', ux: [1, 0], uy: [0, 1],
      o: mine ? [o[0] - mine.lv[0], o[1] - mine.lv[1]] : o,
      unit: 'none', layer: 'water', hd: 0.02, name: 'full ponds',
      info: [id('hydro-info') ? id('hydro-info').textContent : ''] },
      base, inside: Float32Array.from(g.terrain,
        (v) => v === v ? 1 : 0) };
  },
});
})();
