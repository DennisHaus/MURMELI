// added by MURMELI: the link between this page and Grasshopper.
// A = what differs from site to site: show, run, history, geometry
const MURMELI = (A) => {
const M = { rev: 0, job: 0, head: null, lost: false, turn: 0 };
const at = (p) => new URL('./_murmeli/' + p,
  location.origin + location.pathname);
const post = (p, body) => fetch(at(p), { method: 'POST', body });
const make = (tag, o) =>
  Object.assign(document.createElement(tag), o);
const box = make('div', { id: 'ghBox' });
const note = make('div', { id: 'ghNote',
  textContent: 'LINKED TO GRASSHOPPER' });
const say = (t) => { note.textContent = t; };
const runB = make('button', { type: 'button', id: 'ghRun',
  textContent: 'RUN FOR GRASSHOPPER' });
const sendB = make('button', { type: 'button', id: 'ghSend',
  textContent: A.sendText || 'SEND HISTORY' });
const row = make('div', { className: 'button-row' });
row.append(runB, sendB);
box.append(row, note);
const host = A.host && A.host();
if (host) {
  note.className = 'terrain-info';
  box.style.cssText = 'padding:8px ' + (A.pad || '0');
  host.prepend(box);
} else {
  box.style.cssText = 'position:fixed;left:12px;bottom:12px;' +
    'z-index:99999;background:#000d;color:#fff;padding:8px;' +
    'border:1px solid #fff6;font:11px sans-serif';
  for (const b of [runB, sendB]) b.style.cssText = 'margin:0 6px ' +
    '6px 0;padding:6px 8px;background:#000;color:#fff;' +
    'border:1px solid #fff9;font:inherit;cursor:pointer';
  document.body.append(box);
}

// ---- length, JSON, float32 numbers
function pack(head, arrays) {
  let t = JSON.stringify(head);
  const code = new TextEncoder();
  let b = code.encode(t);
  while (b.length % 4) { t += ' '; b = code.encode(t); }
  const n = arrays.reduce((s, a) => s + a.length, 0);
  const out = new ArrayBuffer(4 + b.length + 4 * n);
  new DataView(out).setUint32(0, b.length, true);
  new Uint8Array(out, 4).set(b);
  let o = 4 + b.length;
  for (const a of arrays) {
    new Float32Array(out, o, a.length).set(a); o += 4 * a.length;
  }
  return out;
}
function unpack(buf) {
  const n = new DataView(buf).getUint32(0, true);
  const t = new TextDecoder().decode(new Uint8Array(buf, 4, n));
  return [JSON.parse(t), new Float32Array(buf, 4 + n)];
}

// states: [{ t, zb, z0, h }], rows from south to north
async function send(list) {
  if (!list || !list.length) {
    say('NOTHING TO SEND YET'); return;
  }
  const g = A.geometry(M.head), nums = [];
  const head = { ...g.head, rev: M.rev, job: M.job,
    times: g.table && !g.base ? [] : list.map((f) => f.t),
    table: g.table || null };
  if (g.base) {
    nums.push(g.base, g.inside);
    for (const f of list) nums.push(f.zb, f.z0 || f.zb, f.h);
  }
  say('SENDING');
  try {
    const r = await post('states', pack(head, nums));
    say(r.ok ? (g.base ? list.length +
      (list.length > 1 ? ' STATES' : ' STATE') : 'DATA') +
      ' SENT TO GRASSHOPPER' : 'GRASSHOPPER DID NOT TAKE THE DATA');
  } catch (e) { say('NO CONNECTION TO GRASSHOPPER'); }
}
async function run() {
  const turn = ++M.turn;
  say('RUNNING FOR GRASSHOPPER');
  const tell = (k, n) => {
    if (turn !== M.turn) return;
    say('RUNNING FOR GRASSHOPPER, ' + k + ' OF ' + n);
    post('progress', JSON.stringify({ k, n })).catch(() => {});
  };
  try {
    const list = await A.run(M.head || {}, tell,
      () => turn !== M.turn);
    if (turn === M.turn) await send(list);
  } catch (e) {
    console.error(e);
    if (turn !== M.turn) return;
    say('ERROR: ' + e.message);
    post('error', JSON.stringify({ job: M.job, text: e.message }))
      .catch(() => {});
  }
}
runB.addEventListener('click', run);
sendB.addEventListener('click', async () => {
  try {
    await send(await A.history(M.head || {}));
  } catch (e) { say('ERROR: ' + e.message); }
});

async function ask() {
  try {
    const r = await fetch(at('scene?rev=' + M.rev + '&job=' + M.job),
      { cache: 'no-store' });
    if (r.status === 200) {
      const [head, num] = unpack(await r.arrayBuffer());
      const n = head.nx * head.ny;
      const fresh = head.rev !== M.rev;
      M.rev = head.rev; M.head = head;
      if (fresh) {
        M.turn++;
        say('TERRAIN FROM GRASSHOPPER');
        await A.show(head, num.slice(0, n), num.slice(n, 2 * n));
      }
      if (head.job && head.job !== M.job) {
        M.job = head.job; run();
      }
    }
    if (M.lost) { M.lost = false; say('LINKED TO GRASSHOPPER'); }
  } catch (e) {
    if (e instanceof TypeError && /fetch/i.test(e.message)) {
      if (!M.lost) say('NO CONNECTION TO GRASSHOPPER');
      M.lost = true;
    } else { console.error(e); say('ERROR: ' + e.message); }
  }
  setTimeout(ask, 700);
}
ask();
return { say };
};
// a grid from Grasshopper read at x, y in metres from its corner
const MURMELI_AT = (head, z) => (x, y) => {
  const { nx, ny, cell } = head;
  const u = Math.max(0, Math.min(nx - 1.001, x / cell));
  const v = Math.max(0, Math.min(ny - 1.001, y / cell));
  const i = u | 0, j = v | 0, a = u - i, b = v - j, k = i + j * nx;
  return (z[k] * (1 - a) + z[k + 1] * a) * (1 - b) +
    (z[k + nx] * (1 - a) + z[k + nx + 1] * a) * b;
};
const MURMELI_IN = (head, m) => (x, y) => {
  const i = Math.round(x / head.cell), j = Math.round(y / head.cell);
  return i >= 0 && j >= 0 && i < head.nx && j < head.ny &&
    m[i + j * head.nx] > 0.5;
};
const MURMELI_PICK = (list, n) => {
  const m = Math.min(n, list.length), s = new Set();
  for (let k = 0; k < m; k++)
    s.add(Math.round(k * (list.length - 1) / Math.max(1, m - 1)));
  return [...s].map((k) => list[k]);
};
const MURMELI_WAIT = (ms) => new Promise((r) => setTimeout(r, ms));
