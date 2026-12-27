;(() => { // Climate Data, runs after js/app.js
const A = window.CDAPP;
let rows = null;
const wgs = ([E, N]) => {                    // swisstopo formula
  const y = (E - 2600000) / 1e6, x = (N - 1200000) / 1e6;
  const l = 2.6779094 + 4.728982 * y + 0.791484 * y * x +
    0.1306 * y * x * x - 0.0436 * y * y * y;
  const p = 16.9023892 + 3.238272 * x - 0.270978 * y * y -
    0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x * x * x;
  return [p * 100 / 36, l * 100 / 36];
};
async function daily(head) {
  while (!A.LOC()) await MURMELI_WAIT(200);
  for (let k = 0; k < 150 && !(A.SEL.P || A.SEL.T); k++)
    await MURMELI_WAIT(200);
  const get = async (k) => A.SEL[k] ?
    (await A.cache[k + A.SEL[k]] || {}).ext || {} : {};
  for (let k = 0; k < 100 && !['P', 'T'].some((q) => A.SEL[q] &&
    A.cache[q + A.SEL[q]]); k++) await MURMELI_WAIT(200);
  const P = await get('P'), T = await get('T');
  const last = Date.now(), n = Math.round(365.25 * (head.until || 1));
  rows = [];
  for (let k = n; k >= 0; k--) {
    const d = new Date(last - k * 864e5), y = d.getUTCFullYear();
    const i = Math.floor((Date.UTC(y, d.getUTCMonth(),
      d.getUTCDate()) - Date.UTC(y, 0, 1)) / 864e5);
    const p = P[y] && P[y].mean[i], t = T[y] && T[y].mean[i];
    if (p == null && t == null) continue;
    rows.push([d.toISOString().slice(0, 10), p ?? '', t ?? '']
      .join(';'));
  }
  if (!rows.length) throw new Error('No daily values came in');
  return [{ t: 0 }];
}
MURMELI({
  sendText: 'SEND WEATHER',
  async show(head) {
    if (!head.lv) throw new Error('A place needs LV95');
    while (!A.ST() || !A.LOC()) await MURMELI_WAIT(200);
    const [lat, lon] = wgs([head.lv[0] + head.nx * head.cell / 2,
      head.lv[1] + head.ny * head.cell / 2]);
    await A.setLocation(lat, lon);
  },
  run: daily,
  history: daily,
  geometry() {
    const name = (k) => {
      const s = A.ST().met.find((q) => q.id === A.SEL[k]);
      return s ? s.name : 'none';
    };
    return { head: { kind: 'table', name: A.LOC().name, nx: 0, ny: 0,
      info: ['stations: rain ' + name('P') + ', temperature ' +
        name('T')] },
      table: ['date;precipitation_mm;temperature_C', ...rows] };
  },
});
})();
