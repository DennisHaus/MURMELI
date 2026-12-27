# ================================ link to a web page (127.0.0.1)
# A small server on this computer shows the web tool and passes
# data on. Page and data share one address, so no browser rule is
# in the way, and nothing leaves the computer. The page itself is
# not changed: the lines in PULSE_JS are added on the way.

SITES = [
    ("River Pulse", "https://dennishaus.github.io/riverpulse/"),
    ("Groundwater", "https://dennishaus.github.io/groundwater/"),
    ("Debris Flow Simulator",
     "https://dennishaus.github.io/debris-flow-simulator/"),
    ("Released Rivers",
     "https://dennishaus.github.io/river-meander/"),
    ("Swiss LiDAR Viewer",
     "https://dennishaus.github.io/swiss-copc-potree/"),
    ("Climate Data", "https://dennishaus.github.io/climate-data/"),
    ("Water Retention",
     "https://dennishaus.github.io/water_retention/")]
MIME = {"html": "text/html; charset=utf-8",
        "js": "text/javascript; charset=utf-8",
        "mjs": "text/javascript; charset=utf-8",
        "css": "text/css; charset=utf-8",
        "json": "application/json", "svg": "image/svg+xml",
        "png": "image/png", "jpg": "image/jpeg",
        "wasm": "application/wasm"}

PULSE_JS = r"""
;(() => { // added by MURMELI, runs inside src/app.js
const M = { rev: 0, job: 0, head: null, mask: null, geo: '',
  take: null, first: true, busy: false };
const at = (p) => new URL('./_murmeli/' + p, location.href);
const say = (t) => { $('ghNote').textContent = t; };
const post = (p, body) => fetch(at(p), { method: 'POST', body });

const box = el('div', { id: 'ghBox' });
const row = el('div', { className: 'button-row' });
const runB = el('button', { type: 'button', id: 'ghRun',
  textContent: 'RUN FOR GRASSHOPPER' });
const sendB = el('button', { type: 'button', id: 'ghSend',
  textContent: 'SEND HISTORY' });
row.append(runB, sendB);
box.append(row, el('div', { id: 'ghNote',
  className: 'terrain-info', textContent: 'LINKED TO GRASSHOPPER' }));
document.querySelector('.controls').prepend(box);

// ---- binary: length, JSON, numbers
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

// ---- cells beyond the terrain of Grasshopper leave the model
const start0 = start;
start = function (fresh) {
  if (terrain && terrain.murmeli && scene.type === 'terrain') {
    const m = terrain.murmeli, k = scene.dx / m.cell;
    const out = new Uint8Array(scene.nx * scene.ny);
    let any = false;
    for (let j = 0; j < scene.ny; j++) {
      const r = Math.min(m.rows - 1, Math.round((j + 0.5) * k));
      for (let i = 0; i < scene.nx; i++) {
        const c = Math.min(m.cols - 1, Math.round((i + 0.5) * k));
        if (m.mask[c + r * m.cols] < 0.5) {
          out[i + j * scene.nx] = 1; any = true;
        }
      }
    }
    if (any) {
      scene.outside = out;
      const keep = scene.inletCells.filter((c) => !out[c]);
      if (keep.length) scene.inletCells = keep;
    }
  }
  M.take = null;
  start0(fresh);
};

function show(head, num) {
  const n = head.nx * head.ny;
  const z = num.slice(0, n), mask = num.slice(n, 2 * n);
  const geo = [head.nx, head.ny, head.cell, head.at].join();
  const mine = M.geo === geo ? ops.filter((o) => !o.gh) : [];
  M.geo = geo; M.head = head;
  loadedGrid = { cols: head.nx, rows: head.ny, cell: head.cell,
    x0: 0, y0: 0, z };
  swiss = null;
  const inlet = head.inlet || (terrain && terrain.murmeli &&
    mine.length ? terrain.inlet : null);
  terrain = { grid: loadedGrid, name: 'Grasshopper', area: null,
    inlet, murmeli: { cols: head.nx, rows: head.ny,
      cell: head.cell, mask } };
  const w = Math.min(head.nx, head.ny) * head.cell;
  const B = head.width || Math.max(0.05 * w, 0.05);
  const Q = head.peak || head.base * 3 || Math.pow(B / 3.5, 2);
  const two = (v) => +v.toPrecision(3);
  if (M.first) {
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
  } else if (M.first || state.cells === 'custom') {
    state.cells = 'standard';
  }
  M.first = false;
  ops = [...mine, ...head.ops.map((o) => ({ ...o, gh: true }))];
  useTerrain();
  say('TERRAIN FROM GRASSHOPPER');
}

function geometry() {
  const { nx, ny, dx } = scene;
  if (swiss) {
    const f = swiss.result.frame, o = f.toWorld([0, 0]);
    const a = f.toWorld([1, 0]), b = f.toWorld([0, 1]);
    return { nx, ny, dx, kind: 'lv95', o,
      ux: [a[0] - o[0], a[1] - o[1]], uy: [b[0] - o[0], b[1] - o[1]],
      name: swiss.result.info.river.split(' | ')[0] };
  }
  const gh = !!(terrain && terrain.murmeli &&
    scene.type === 'terrain');
  return { nx, ny, dx, kind: gh ? 'gh' : 'local',
    o: terrain && scene.x0 ? [scene.x0, scene.y0] : [0, 0],
    ux: [1, 0], uy: [0, 1], name: gh ? 'Grasshopper' : state.scene };
}

async function send(list) {
  if (list.length < 1) {
    say('NOTHING TO SEND YET, PRESS PLAY'); return;
  }
  const n = scene.nx * scene.ny;
  const inside = new Float32Array(n).fill(1);
  if (scene.outside) for (let c = 0; c < n; c++)
    if (scene.outside[c]) inside[c] = 0;
  const keys = ['d50', 'cohesion', 'roots', 'erodibility', 'base',
    'peak', 'duration', 'interval', 'flowMode', 'acceleration',
    'supply', 'erodible', 'channelDepth', 'inletWidth', 'cells'];
  const head = { ...geometry(), rev: M.rev, job: M.job,
    hd: list[0].hd,
    times: list.map((f) => f.stats.time),
    flow: list.map((f) => f.stats.Q),
    inlet: terrain ? terrain.inlet : null,
    settings: Object.fromEntries(keys.map((k) => [k, state[k]])) };
  const nums = [scene.zb, inside];
  for (const f of list) nums.push(f.zb, f.z0, f.h);
  say('SENDING ' + list.length + ' STATES');
  try {
    const r = await post('states', pack(head, nums));
    say(r.ok ? list.length + ' STATES SENT TO GRASSHOPPER'
      : 'GRASSHOPPER DID NOT TAKE THE STATES');
  } catch (e) { say('NO CONNECTION TO GRASSHOPPER'); }
}

// ---- equal steps of river time, every state kept
function run(hours, count) {
  M.take = null;
  start(false);
  const every = hours * 3600 / count;
  M.take = { every, count, list: [], from: performance.now() };
  worker.postMessage({ type: 'every', value: every });
  setRunning(true);
  say('RUNNING FOR GRASSHOPPER');
}
const frame0 = worker.onmessage;
worker.onmessage = (e) => {
  frame0(e);
  const f = e.data, T = M.take;
  if (!T || f.type !== 'frame' || f.session !== session) return;
  const last = T.list[T.list.length - 1];
  if (!last || f.stats.time > last.stats.time + 0.01 * T.every) {
    T.list.push({ stats: f.stats, hd: f.hd, zb: f.zb, z0: f.z0,
      h: f.h });
    const k = T.list.length - 1;
    say('RUNNING FOR GRASSHOPPER, STATE ' + k + ' OF ' + T.count);
    post('progress', JSON.stringify({ k, n: T.count }))
      .catch(() => {});
  }
  if (T.list.length > T.count) {
    M.take = null;
    worker.postMessage({ type: 'every', value: 0 });
    setRunning(false);
    send(T.list);
  }
  worker.postMessage({ type: 'drawn' });
};

runB.addEventListener('click', () => {
  const h = M.head;
  run(h ? h.hours : 3 * state.duration / 3600, h ? h.count : 12);
});
sendB.addEventListener('click', () => {
  const max = 1 + (M.head ? M.head.count : 12), n = history.length;
  const pick = new Set(), m = Math.min(max, n);
  for (let k = 0; k < m; k++)
    pick.add(Math.round(k * (n - 1) / Math.max(1, m - 1)));
  send([...pick].map((k) => history[k]));
});

// ---- ask Grasshopper for a new terrain or a new run
async function ask() {
  try {
    const r = await fetch(at('scene?rev=' + M.rev + '&job=' + M.job),
      { cache: 'no-store' });
    if (r.status === 200) {
      const [head, num] = unpack(await r.arrayBuffer());
      if (head.rev !== M.rev) { M.rev = head.rev; show(head, num); }
      M.head = head;
      if (head.job && head.job !== M.job) {
        M.job = head.job; run(head.hours, head.count);
      }
    }
    if (M.lost) { M.lost = false; say('LINKED TO GRASSHOPPER'); }
  } catch (e) {
    if (!M.lost) { console.warn(e); M.lost = true;
      say('NO CONNECTION TO GRASSHOPPER'); }
  }
  setTimeout(ask, 700);
}
ask();
})();
"""


def pack_scene(head, arrays):
    """uint32 length, JSON, then float32 numbers."""
    import json
    b = json.dumps(head).encode("utf-8")
    b += b" " * (-len(b) % 4)
    return (np.array([len(b)], "<u4").tobytes() + b + b"".join(
        np.asarray(a, "<f4").tobytes() for a in arrays))


def unpack_states(b):
    import json
    n = int(np.frombuffer(b[:4], "<u4")[0])
    head = json.loads(b[4:4 + n].decode("utf-8"))
    num = np.frombuffer(b[4 + n:], "<f4")
    ny, nx = int(head["ny"]), int(head["nx"])
    k = 2 + 3 * len(head["times"])
    if num.size != k * nx * ny or k < 5:
        raise ValueError("incomplete data")
    return head, num.reshape(k, ny, nx)


def fetch_page(base, path):
    """A file of the web tool: from the web, kept on disk so the
    tool also opens without internet."""
    import os
    import re
    import tempfile
    import urllib.request
    path = path or "index.html"
    if not re.match(r"^[\w\-./]+$", path) or ".." in path:
        return None
    disk = os.path.join(tempfile.gettempdir(), "murmeli_web",
                        base.rstrip("/").split("/")[-1],
                        *path.split("/"))
    try:
        rq = urllib.request.Request(base + path, headers={
            "User-Agent": "MURMELI Grasshopper plug-in"})
        with urllib.request.urlopen(rq, timeout=20) as r:
            b = r.read()
        try:
            os.makedirs(os.path.dirname(disk), exist_ok=True)
            with open(disk, "wb") as f:
                f.write(b)
        except Exception:
            pass
        return b
    except Exception:
        if os.path.exists(disk):
            with open(disk, "rb") as f:
                return f.read()
        raise


def on_ui(fn):
    Rhino.RhinoApp.InvokeOnUiThread(System.Action(fn))


def start_link(ses, comp, base):
    """Server for one component. ses is shared with it."""
    import json
    import secrets
    import threading
    from http.server import (BaseHTTPRequestHandler,
                             ThreadingHTTPServer)
    from urllib.parse import parse_qs, urlsplit
    token = secrets.token_urlsafe(12)
    root = "/" + token + "/"

    def rerun():
        try:
            comp.ExpireSolution(True)
        except Exception:
            pass

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def reply(self, code, body=b"", ctype="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if body:
                self.wfile.write(body)

        def inner(self):
            """Path behind the secret word; None = refused."""
            u = urlsplit(self.path)
            if self.headers.get("Host") != ses["host"] or \
                    not u.path.startswith(root):
                return None, {}
            return u.path[len(root):], parse_qs(u.query)

        def do_GET(self):
            p, q = self.inner()
            if p is None:
                return self.reply(404)
            if p == "_murmeli/scene":
                ses["seen"] = time.time()
                sc_ = ses.get("scene")
                if sc_ is None or (
                        q.get("rev") == [str(sc_["rev"])] and
                        sc_["job"] in (0, int(q.get(
                            "job", ["0"])[0]))):
                    return self.reply(204)
                head = dict(sc_["head"], rev=sc_["rev"],
                            job=sc_["job"])
                return self.reply(200, pack_scene(
                    head, sc_["arrays"]),
                    "application/octet-stream")
            try:
                b = fetch_page(base, p)
            except Exception as e:
                ses["error"] = str(e)
                return self.reply(502, b"The web page could not "
                                  b"be loaded. Check the internet "
                                  b"connection.")
            if b is None:
                return self.reply(404)
            if p == "src/app.js":
                b += PULSE_JS.encode("utf-8")
            ext = (p or "index.html").rsplit(".", 1)[-1].lower()
            self.reply(200, b, MIME.get(
                ext, "application/octet-stream"))

        def do_POST(self):
            p, _ = self.inner()
            n = int(self.headers.get("Content-Length") or 0)
            b = self.rfile.read(n)
            if p == "_murmeli/progress":
                d = json.loads(b.decode("utf-8"))
                ses["prog"] = (int(d["k"]), int(d["n"]))
                ses["seen"] = time.time()
                self.reply(200)

                def tell():
                    show_progress(d["k"] / float(max(1, d["n"])),
                                  "river", keep=True)
                on_ui(tell)
            elif p == "_murmeli/states":
                try:
                    ses["got"] = unpack_states(b)
                    ses["new"] = True
                except Exception as e:
                    ses["error"] = str(e)
                    return self.reply(400)
                self.reply(200)
                on_ui(rerun)
            else:
                self.reply(404)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    ses["srv"] = srv
    ses["host"] = "127.0.0.1:{}".format(srv.server_address[1])
    ses["url"] = "http://" + ses["host"] + root
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def window_open(ses):
    """Is the page showing (window, or a browser that asks)?"""
    return ses.get("form") is not None or \
        time.time() - ses.get("seen", 0.0) < 8.0


def open_page(ses, url, title, mode):
    """In a window that belongs to Rhino, or in the browser. The
    window opens after the solution, never in the middle of it;
    if that fails, the browser takes over."""
    ses["opened"] = time.time()
    if mode == 0:
        open_in_browser(url)
        return

    def later():
        try:
            show_window(ses, url, title, mode == 2)
        except Exception as e:
            ses["form"] = ses["view"] = None
            ses["error"] = "no window ({}), opened in the " \
                "browser".format(e)
            open_in_browser(url)
    try:
        import clr
        clr.AddReference("Eto")
    except Exception:
        pass
    try:
        import Eto.Forms as ef
        ef.Application.Instance.AsyncInvoke(System.Action(later))
    except Exception:
        later()


def show_window(ses, url, title, top):
    import Eto.Drawing as ed
    import Eto.Forms as ef
    f = ses.get("form")
    if f is None:
        f = ef.Form()
        f.ClientSize = ed.Size(1180, 760)
        f.Resizable = True
        view = ef.WebView()
        f.Content = view
        try:
            f.Owner = Rhino.UI.RhinoEtoApp.MainWindow
        except Exception:
            pass

        def closed(s, e):
            ses["form"] = None
            ses["view"] = None
        f.Closed += closed
        ses["form"], ses["view"] = f, view
    f.Title = title
    f.Topmost = top
    ses["view"].Url = System.Uri(url)
    f.Show()
    f.BringToFront()
