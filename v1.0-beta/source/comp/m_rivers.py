

DESCRIPTIONS = {
    "browse": (
        "Connect a Button: the swisstopo map opens in your web\n"
        "browser; choose the area and press 'Use this area'."),
    "area": (
        "Closed curve(s) in the model: their bounding box is\n"
        "the area, e.g. 'area_out' of swisstopo Download or\n"
        "Site Plan (List Access)."),
    "terrain": (
        "Terrain mesh or cloud: sets the area when no 'area'\n"
        "is given, lays the rivers on the ground and checks\n"
        "that they flow downhill (List Access)."),
    "origin": (
        "LV95 coordinates of the model origin, e.g. 'shift'.\n"
        "Empty = no shift (LV95)."),
    "file": (
        "swissTLM3D as GeoPackage (.gpkg, unzipped): original\n"
        "lines with heights and names, no internet needed.\n"
        "Empty = swisstopo vector tiles."),
    "min_order": (
        "Smallest stream order shown (default 1 = all). 2\n"
        "drops the spring streams, 3 and more leaves the\n"
        "larger rivers. Handy for large areas."),
    "culverts": (
        "Show underground reaches (default True). False leaves\n"
        "them out; the orders still count them."),
    "rivers": (
        "One curve per reach (confluence to confluence), in\n"
        "flow direction, largest river first. 'names',\n"
        "'orders', 'kinds' and 'lengths' have the same order."),
    "names": "Name of the river or stream of every reach.",
    "orders": (
        "Stream order after Strahler: 1 = spring stream; where\n"
        "two of the same order meet it rises by one. Counted\n"
        "within the loaded map: a river that enters from far\n"
        "outside gets a lower order than in reality."),
    "kinds": (
        "river, stream, canal, culvert or seasonal (dry at\n"
        "times). With 'file', streams of order 4 and\n"
        "more count as rivers."),
    "lengths": "Length of every reach in m.",
    "sources": "Points where a stream begins.",
    "confluences": "Points where rivers meet.",
    "inflow": (
        "Short lines across every river where it enters the\n"
        "area, largest first: for 'inflow' of Flood."),
    "discharge": (
        "Mean flow in m3/s of every river in 'inflow', same\n"
        "order: for 'discharge' of Flood. Modelled natural flow\n"
        "1981-2000 of the FOEN, about 17 % error, without power\n"
        "plants. 0 = no value (catchment under 3 or over\n"
        "500 km2). This is normal flow: a flood is many\n"
        "times higher, so multiply it."),
    "month": (
        "Month for 'discharge', 1-12 (default 0 = mean of the\n"
        "year). 6 shows the snowmelt in the Alps, 1 the low\n"
        "water of winter."),
    "outflow": "Points where rivers leave the area.",
    "lakes": "Outlines of lakes and ponds.",
    "banks": "Outlines of rivers wide enough for an area.",
    "area_out": "The area as a curve, for the other imports.",
    "shift": (
        "Suggested model origin in LV95: the lower left\n"
        "kilometre corner of the area (or 'origin', when it\n"
        "is given). Nothing is moved by default."),
}
OUTPUT_NAMES = ["rivers", "names", "orders", "kinds", "lengths",
                "sources", "confluences", "inflow", "discharge",
                "outflow", "lakes", "banks", "area_out", "shift",
                "info"]
RETRY_S = 20.0         # s before failed data is loaded again
MAX_FLOWS = 20         # rivers looked up for 'discharge'
IDENTIFY = ("https://api3.geo.admin.ch/rest/services/api/"
            "MapServer/identify?")
MARGIN = 1000.0        # m loaded around the area, for the orders


# ==================================================== vector tiles

def tile_kind(p):
    """Kind of a waterway of the base map, None = not a river."""
    c = str(p.get("class", ""))
    if c in ("riverbank", "shoreline", "shoreline_changing_level",
             "pressurised"):
        return None
    if str(p.get("brunnel", "")) == "tunnel":
        return "culvert"
    if str(p.get("intermittent", "0")).lower() in ("1", "true",
                                                   "1.0"):
        return "seasonal"
    if c in ("canal", "ditch", "drain"):
        return "canal"
    return "river" if c == "river" else "stream"


def rivers_from_tiles(bb, log, prog=None):
    """-> lines [(P (n, 2), name, kind)], water polygons
    [(rings, 'lake' or 'river')], in LV95."""
    z, keys, bufs = vt_load(bb, log, prog)
    lines, water = [], []
    for (tx, ty), buf in zip(keys, bufs):
        if not buf:
            continue
        lays, ext = mvt_decode(buf, ("waterway", "water"))
        box = ((0.0, 0.0), (float(ext), float(ext)))
        for p, typ, parts in lays.get("waterway", []):
            kind = tile_kind(p)
            if typ != 2 or kind is None:
                continue
            nm = str(p.get("name") or p.get("name:de") or
                     p.get("name:latin") or "").strip()
            for P in parts:
                for run in clip_line(P, *box):
                    lines.append((tile_lv95(tx, ty, z, ext, run),
                                  nm, kind))
        for p, typ, parts in lays.get("water", []):
            if typ != 3:
                continue
            kind = "river" if str(p.get("class", "")) in (
                "river", "canal", "stream") else "lake"
            for poly in mvt_polygons(parts):
                for cp in clip_poly(poly, *box):
                    water.append(([tile_lv95(tx, ty, z, ext, r)
                                   for r in cp], kind))
    log.append("swisstopo base map (swissTLM3D), zoom {}".format(z))
    return lines, water


# ====================================================== GeoPackage

def wkb_parts(b, i=0):
    """Lines or rings of a WKB geometry. -> [(n, 2 or 3)], next"""
    import struct
    e = "<" if b[i] == 1 else ">"
    t = struct.unpack_from(e + "I", b, i + 1)[0]
    i += 5
    dim = 2
    if t & 0x80000000:
        dim += 1
    if t & 0x40000000:
        dim += 1
    if t & 0x20000000:
        i += 4
    t &= 0x0FFFFFFF
    dim += {0: 0, 1: 1, 2: 1, 3: 2}.get(t // 1000, 0)
    t %= 1000

    def seq(i):
        n = struct.unpack_from(e + "I", b, i)[0]
        i += 4
        A = np.frombuffer(b, e + "f8", n * dim, i).reshape(n, dim)
        return A[:, :min(dim, 3)].astype(float), i + 8 * n * dim
    if t in (2, 8):                       # line, arcs as points
        A, i = seq(i)
        return [A], i
    n = struct.unpack_from(e + "I", b, i)[0]
    i += 4
    out = []
    if t == 3:                            # polygon
        for _ in range(n):
            A, i = seq(i)
            out.append(A)
        return out, i
    for _ in range(n):                    # multi and compound
        A, i = wkb_parts(b, i)
        out += A
    if t == 9 and len(out) > 1:
        out = [np.vstack([out[0]] + [a[1:] for a in out[1:]])]
    return out, i


def gpkg_geometry(b):
    """Geometry blob of a GeoPackage -> parts."""
    if b is None or bytes(b[:2]) != b"GP":
        return []
    b = bytes(b)
    env = (b[3] >> 1) & 7
    k = 8 + {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}.get(env, 0)
    return wkb_parts(b, k)[0] if len(b) > k + 9 else []


def gpkg_rows(con, table, bb, want):
    """Rows of a table in the box bb. -> [(dict, blob)]"""
    cur = con.cursor()
    geom = cur.execute(
        "SELECT column_name FROM gpkg_geometry_columns WHERE "
        "table_name = ?", (table,)).fetchone()[0]
    cols = [r[1] for r in cur.execute(
        'PRAGMA table_info("{}")'.format(table))]
    pk = [r[1] for r in cur.execute(
        'PRAGMA table_info("{}")'.format(table)) if r[5]]
    low = {c.lower(): c for c in cols}
    use = [low[w] for w in want if w in low]
    sel = ", ".join(['t."{}"'.format(c) for c in use + [geom]])
    rt = "rtree_{}_{}".format(table, geom)
    has = cur.execute("SELECT count(*) FROM sqlite_master WHERE "
                      "name = ?", (rt,)).fetchone()[0]
    if has:
        q = ('SELECT {} FROM "{}" t JOIN "{}" r ON t."{}" = r.id '
             'WHERE r.maxx >= ? AND r.minx <= ? AND r.maxy >= ? '
             'AND r.miny <= ?').format(
                 sel, table, rt, pk[0] if pk else "rowid")
        rows = cur.execute(q, (bb[0], bb[2], bb[1], bb[3]))
    else:
        rows = cur.execute('SELECT {} FROM "{}" t'.format(sel,
                                                          table))
    return [({c.lower(): v for c, v in zip(use, r[:-1])}, r[-1])
            for r in rows]


def gpkg_kind(p):
    """Kind of a TLM_FLIESSGEWAESSER row, None = not a river."""
    o = str(p.get("objektart") or "").lower()
    v = str(p.get("verlauf") or "").lower()
    if "druck" in o:                      # penstocks, galleries
        return None
    if "seeachse" in o:
        return "lake axis"
    if "unterird" in v:
        return "culvert"
    if "trocken" in o:
        return "seasonal"
    if "bisse" in o or "suone" in o or "kanal" in o:
        return "canal"
    return "stream"


def rivers_from_file(path, bb, log, prog=None):
    """Network from a swissTLM3D GeoPackage, as tiles above."""
    import sqlite3
    if not os.path.isfile(path):
        raise ValueError("file not found: {}".format(path))
    if path.lower().endswith(".zip"):
        raise ValueError("unzip the GeoPackage first and connect "
                         "the .gpkg file")
    con = sqlite3.connect(path)
    try:
        try:
            names = [r[0] for r in con.execute(
                "SELECT table_name FROM gpkg_geometry_columns")]
        except sqlite3.DatabaseError:
            raise ValueError("this is not a GeoPackage")

        def find(word):
            c = [n for n in names if word in n.lower()]
            return min(c, key=len) if c else None
        t = find("fliessgew")
        if t is None:
            raise ValueError("no layer with 'fliessgewaesser' in "
                             "the file (swissTLM3D is needed)")
        lines, water = [], []
        for p, blob in gpkg_rows(con, t, bb, (
                "objektart", "verlauf", "name")):
            kind = gpkg_kind(p)
            if kind is None:
                continue
            for P in gpkg_geometry(blob):
                if P.shape[0] > 1:
                    lines.append((P, str(p.get("name") or ""),
                                  kind))
        if prog is not None:
            prog(0.6, "lakes")
        t2 = find("bodenbedeckung")
        if t2 is not None:
            for p, blob in gpkg_rows(con, t2, bb, ("objektart",)):
                o = str(p.get("objektart") or "").lower()
                if "gewaesser" not in o:
                    continue
                rings = [r[:, :2] for r in gpkg_geometry(blob)]
                if rings:
                    water.append((rings, "lake" if "steh" in o
                                  else "river"))
    finally:
        con.close()
    log.append("swissTLM3D: {}".format(os.path.basename(path)))
    return lines, water


# ========================================================= network

def split_at_ends(L, tol_):
    """Cut every line where the end of another line meets it, so
    that all confluences are ends. L: [(P, name, kind)]"""
    from scipy.spatial import cKDTree
    A = np.vstack([P[:-1, :2] for P, _, _ in L])
    B = np.vstack([P[1:, :2] for P, _, _ in L])
    lid = np.repeat(np.arange(len(L)),
                    [P.shape[0] - 1 for P, _, _ in L])
    first = np.concatenate([[0], np.cumsum(
        [P.shape[0] - 1 for P, _, _ in L])])
    d = B - A
    ln = np.hypot(d[:, 0], d[:, 1])
    # sample points every 10 m along all segments
    k = np.maximum(1, np.ceil(ln / 10.0).astype(int))
    sid = np.repeat(np.arange(ln.size), k)
    off = np.arange(sid.size) - np.repeat(
        np.concatenate([[0], np.cumsum(k)[:-1]]), k)
    S = A[sid] + d[sid] * ((off + 0.5) / k[sid])[:, None]
    tree = cKDTree(S)
    E = np.vstack([[P[0, :2], P[-1, :2]] for P, _, _ in L])
    cuts = {}
    for e, hits in enumerate(tree.query_ball_point(E, 5.0 + tol_)):
        for g_ in set(sid[hits].tolist()):
            if lid[g_] == e // 2 or ln[g_] < 1e-9:
                continue
            t = float(np.clip(((E[e] - A[g_]) * d[g_]).sum()
                              / ln[g_] ** 2, 0, 1))
            q = A[g_] + t * d[g_]
            if np.hypot(*(q - E[e])) > tol_:
                continue
            P = L[lid[g_]][0]
            if min(np.hypot(*(q - P[0, :2])),
                   np.hypot(*(q - P[-1, :2]))) <= tol_:
                continue
            cuts.setdefault(int(lid[g_]), []).append(
                (int(g_ - first[lid[g_]]) + t))
    out = []
    for i, (P, nm, kd) in enumerate(L):
        c = sorted(cuts.get(i, []))
        if not c:
            out.append((P, nm, kd))
            continue
        last, cur = 0.0, [P[0]]
        for t in c + [P.shape[0] - 1.0]:
            for j in range(int(math.floor(last)) + 1,
                           int(math.ceil(t))):
                cur.append(P[j])
            j = min(int(t), P.shape[0] - 2)
            q = P[j] + (t - j) * (P[j + 1] - P[j])
            cur.append(q)
            R = np.array(cur)
            if np.hypot(*np.diff(R[:, :2], axis=0).T).sum() > tol_:
                out.append((R, nm, kd))
                cur = [q]
                last = t
            else:
                cur.pop()
    return out


def lake_groups(water, tol_):
    """Lake pieces that touch (tile seams) -> group per piece."""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    lk = [r[0] for r, k in water if k == "lake"]
    if not lk:
        return [], np.zeros(0, int)
    V = np.vstack(lk)
    pid = np.repeat(np.arange(len(lk)), [r.shape[0] for r in lk])
    pr = cKDTree(V).query_pairs(tol_, output_type="ndarray")
    a, b = pid[pr[:, 0]], pid[pr[:, 1]]
    _, grp = connected_components(coo_matrix(
        (np.ones(a.size), (a, b)), shape=(len(lk), len(lk))), False)
    return lk, grp


def build_network(L, water, tol_, zfun=None):
    """Lines -> reaches from confluence to confluence.
    -> list of dicts (P, name, kind, a, b, order), node
    positions, number of reaches turned round."""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    L = [l for l in L if np.hypot(*np.diff(
        l[0][:, :2], axis=0).T).sum() > tol_]
    if not L:
        return [], {}, 0
    L = split_at_ends(L, tol_)
    E = np.vstack([[P[0, :2], P[-1, :2]] for P, _, _ in L])
    pr = cKDTree(E).query_pairs(tol_, output_type="ndarray")
    n = E.shape[0]
    _, node = connected_components(coo_matrix(
        (np.ones(pr.shape[0]), (pr[:, 0], pr[:, 1])),
        shape=(n, n)), False)
    # lines that end at a lake meet in the lake
    lk, grp = lake_groups(water, tol_)
    if lk and not any(k == "lake axis" for _, _, k in L):
        base = int(node.max()) + 1
        for r, gr in zip(lk, grp.tolist()):
            a, b = r.min(0) - 3 * tol_, r.max(0) + 3 * tol_
            near = np.flatnonzero(((E >= a) & (E <= b)).all(1))
            if near.size == 0:
                continue
            d, _ = seg_nearest(E[near], np.column_stack(
                [r, np.zeros(r.shape[0])]))
            hit = near[in_poly(E[near], r) | (d <= 3 * tol_)]
            for q in set(node[hit].tolist()):
                node[node == q] = base + gr
    ends = [[int(node[2 * i]), int(node[2 * i + 1])]
            for i in range(len(L))]
    R = [{"P": P, "name": nm, "kind": kd, "a": e[0], "b": e[1]}
         for (P, nm, kd), e in zip(L, ends)]
    # a piece twice (tile seams), or a loop within one lake
    seen, keep = set(), []
    for r in R:
        m_ = r["P"][:, :2].mean(0)
        k = (min(r["a"], r["b"]), max(r["a"], r["b"]),
             int(m_[0] / 3.0), int(m_[1] / 3.0))
        if k in seen:
            continue
        seen.add(k)
        keep.append(r)
    R = keep
    # one reach between two confluences
    ins, outs = {}, {}
    for r in R:
        outs.setdefault(r["a"], []).append(r)
        ins.setdefault(r["b"], []).append(r)
    done, chains = set(), []

    def through(q, r):
        i, o = ins.get(q, []), outs.get(q, [])
        return len(i) == 1 and len(o) == 1 and i[0] is not o[0] \
            and i[0]["kind"] == o[0]["kind"] and \
            np.hypot(*(i[0]["P"][-1, :2] -
                       o[0]["P"][0, :2])) <= 2 * tol_
    for start in (True, False):           # then closed loops
        for r in R:
            if id(r) in done or (start and through(r["a"], r)):
                continue
            ch, q = [r], r
            done.add(id(r))
            while through(q["b"], q):
                q = outs[q["b"]][0]
                if id(q) in done:
                    break
                done.add(id(q))
                ch.append(q)
            by = {}
            for c in ch:
                if c["name"]:
                    by[c["name"]] = by.get(c["name"], 0.0) + float(
                        np.hypot(*np.diff(c["P"][:, :2],
                                          axis=0).T).sum())
            chains.append({
                "P": np.vstack([ch[0]["P"]] + [c["P"][1:]
                                               for c in ch[1:]]),
                "name": max(by, key=by.get) if by else "",
                "kind": r["kind"], "a": r["a"], "b": ch[-1]["b"]})
    # uphill lines are turned (only when a terrain is there)
    nt = 0
    if zfun is not None:
        for r in chains:
            z = zfun(r["P"][[0, -1], :2])
            if np.isfinite(z).all() and z[1] - z[0] > 1.0:
                r["P"] = r["P"][::-1]
                r["a"], r["b"] = r["b"], r["a"]
                nt += 1
    strahler(chains)
    pos = {}
    for r in chains:
        pos.setdefault(r["a"], r["P"][0, :2])
        pos.setdefault(r["b"], r["P"][-1, :2])
    return chains, pos, nt


def strahler(R):
    """Stream order after Strahler for reaches with nodes a, b.
    Two arms of one river that meet again do not raise it."""
    ins, outs = {}, {}
    for r in R:
        r["order"], r["tag"] = 0, None
        outs.setdefault(r["a"], []).append(r)
        ins.setdefault(r["b"], []).append(r)
    left = {q: len(ins.get(q, [])) for q in outs}
    todo = [q for q in outs if left[q] == 0]
    open_ = set(outs)

    def settle(q):
        up = [r for r in ins.get(q, []) if r["order"] > 0]
        m, tag = 1, None
        if up:
            m = max(r["order"] for r in up)
            top = [r["tag"] for r in up if r["order"] == m]
            free = sum(1 for t in top if t is None)
            tags = set(t for t in top if t is not None)
            if free + len(tags) > 1:
                m += 1
            elif tags and len(top) == 1:
                tag = top[0]
        o = outs[q]
        for r in o:
            r["order"] = m
            r["tag"] = (q, m) if len(o) > 1 else tag
            if r["b"] in left:
                left[r["b"]] -= 1
                if left[r["b"]] == 0 and r["b"] in open_:
                    todo.append(r["b"])
    while open_:
        while todo:
            q = todo.pop()
            if q in open_:
                open_.discard(q)
                settle(q)
        if open_:
            # a loop: start where most is known already
            q = max(open_, key=lambda k: (max(
                [r["order"] for r in ins.get(k, [])] or [0]), -k))
            open_.discard(q)
            settle(q)


# ============================================================ main

def start_job(jkey, step, fn):
    """Run fn(log, prog) in the background, with progress."""
    import threading
    import scriptcontext as sc
    comp = ghenv.Component
    job = {"state": "running", "frac": 0.0, "step": step,
           "res": None, "log": [], "error": None}
    sc.sticky[jkey] = job

    def poke():
        def rerun():
            try:
                comp.ExpireSolution(True)
            except Exception:
                pass
        Rhino.RhinoApp.InvokeOnUiThread(System.Action(rerun))

    def prog(f, step):
        job["frac"], job["step"] = f, step

    def ticker():
        while job["state"] == "running":
            time.sleep(1.5)
            if job["state"] == "running":
                poke()

    def work():
        try:
            job["res"] = fn(job["log"], prog)
        except Exception as e:
            job["error"] = str(e)
        job["frac"], job["t"] = 1.0, time.time()
        job["state"] = "done"
        poke()
    threading.Thread(target=work, daemon=True).start()
    threading.Thread(target=ticker, daemon=True).start()
    return job


MQ = "ch.bafu.mittlere-abfluesse"
MONTHS = ("jahr", "jan", "feb", "mar", "apr", "mai", "jun", "jul",
          "aug", "sep", "okt", "nov", "dez")


def mean_flow(x, y, d):
    """Mean flow in m3/s (year and 12 months) of the river at
    LV95 x, y that runs in direction d; None = no value there.
    One request to the map service of the Confederation."""
    import json
    import urllib.parse
    r = 60.0                    # m: the two networks differ a bit
    q = urllib.parse.urlencode({
        "geometry": "{:.1f},{:.1f}".format(x, y),
        "geometryType": "esriGeometryPoint", "sr": 2056,
        "layers": "all:" + MQ, "tolerance": int(r),
        "mapExtent": "{:.0f},{:.0f},{:.0f},{:.0f}".format(
            x - 500, y - 500, x + 500, y + 500),
        "imageDisplay": "1000,1000,96", "returnGeometry": "true",
        "geometryFormat": "geojson", "lang": "en"})
    js = json.loads(get_url(IDENTIFY + q, timeout=15)
                    .decode("utf-8"))
    best = None
    p = np.array([[x, y]])
    for f in js.get("results", []):
        a = f.get("properties") or f.get("attributes") or {}
        v = [a.get("mqn_" + m) for m in MONTHS]
        if v[0] is None:
            continue
        ge = f.get("geometry") or {}
        c = ge.get("coordinates") or []
        parts = [c] if ge.get("type") == "LineString" else c
        for L in parts:
            L = np.asarray(L, float)
            if L.ndim != 2 or L.shape[0] < 2:
                continue
            L = np.column_stack([L[:, :2], np.zeros(L.shape[0])])
            ds = float(seg_nearest(p, L)[0][0])
            if ds > r:
                continue
            # a side stream that joins here runs across: the line
            # along the river wins
            k = int(np.argmin(np.hypot(*(
                (L[:-1, :2] + L[1:, :2]) / 2.0 - p).T)))
            t = L[k + 1, :2] - L[k, :2]
            along = abs(float(t @ d)) / (np.hypot(*t) or 1.0)
            score = ds + 60.0 * (1.0 - along)
            if best is None or score < best[0]:
                best = (score, v)
    if best is None:
        return None
    y0 = float(best[1][0])
    return [y0 if v is None else float(v) for v in best[1]]


def mean_flows(P, D, log, prog):
    """mean_flow for a few points, one after the other."""
    res = []
    for k, (p, d) in enumerate(zip(P, D)):
        prog(k / float(len(P)), "mean flow {}/{}".format(
            k + 1, len(P)))
        res.append(mean_flow(p[0], p[1], d))
    return res


def is_stale(job):
    """Failed or incomplete, and long enough ago to try again
    (at once would repeat it for ever)."""
    return job is None or (
        job["state"] == "done" and (job["error"] or job.get("part"))
        and time.time() - job["t"] > RETRY_S)


def river_box(ext):
    """Box in model units, terrain or None, LV95 origin."""
    s = m_per_unit()
    org = load_points("origin")
    crvs = load_curves("area")
    mesh = load_surface("terrain")
    tag = lv95_tag(crvs)
    bbs = [c.GetBoundingBox(True) for c in crvs]
    if not bbs and mesh is not None:
        bbs = [mesh.GetBoundingBox(True)]
    ox, oy = (org[0].X, org[0].Y) if org else (0.0, 0.0)
    if bbs:
        lo = (min(b.Min.X for b in bbs), min(b.Min.Y for b in bbs))
        hi = (max(b.Max.X for b in bbs), max(b.Max.Y for b in bbs))
        if not org and tag is not None:
            ox, oy = tag
    elif ext is not None:
        lo = ((ext[0] - ox) / s, (ext[1] - oy) / s)
        hi = ((ext[2] - ox) / s, (ext[3] - oy) / s)
    else:
        return None
    return lo, hi, mesh, ox, oy, org


def outlines(water, kind, lo, hi, mod, heights, tol_):
    """Closed curves of lakes or wide rivers, seams joined, flat
    at the middle height of their shore."""
    fo, fh = [], []
    for rings, k in water:
        if k != kind:
            continue
        for cp in clip_poly([mod(r) for r in rings], lo, hi):
            for i, r in enumerate(cp):
                c = rg.PolylineCurve([rg.Point3d(x, y, 0.0)
                                      for x, y in r.tolist()])
                (fh if i else fo).append(c)
    m = merge(fo, fh, tol_) if len(fo) > 1 else None
    res = m if m is not None else fo + fh
    if heights is not None:
        for c in res:
            P = curve_polyline(c, (hi[0] - lo[0]) / 200.0)
            c.Translate(0.0, 0.0, float(np.median(
                heights(P[:, :2]))))
    return res


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    import scriptcontext as sc
    s = m_per_unit()
    ext = sc.sticky.get(map_key())
    if not isinstance(ext, tuple):
        ext = None
    if get_opt("browse", False, bool):
        try:
            open_map(ext, map_key())
            remark("The map opened in your web browser. Choose "
                   "the area and press 'Use this area'.")
        except Exception as e:
            error("The map could not be opened: {}".format(e))
    box = river_box(ext)
    if box is None:
        remark("Draw an area, connect a terrain, or press "
               "'browse' to choose the area on the map.")
        out["info"] = "No area."
        return out
    lo, hi, mesh, ox, oy, org = box
    bb = (ox + lo[0] * s, oy + lo[1] * s,
          ox + hi[0] * s, oy + hi[1] * s)
    if not (2.4e6 < bb[0] < 2.9e6 and 1.0e6 < bb[1] < 1.4e6):
        error("The area is not in Switzerland (LV95 {:.0f}, {:.0f})"
              ". Give 'origin' (LV95 of the model origin) or work "
              "in LV95.".format(bb[0], bb[1]))
        return out
    if max(bb[2] - bb[0], bb[3] - bb[1]) > 25000.0:
        error("The area is larger than 25 km. Choose a smaller "
              "one.")
        return out
    out["shift"] = suggested_shift(org, ox, oy, bb[0], bb[1])
    out["area_out"] = tag_lv95(rg.PolylineCurve([
        rg.Point3d(x, y, 0.0) for x, y in
        ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]),
         (lo[0], hi[1]), (lo[0], lo[1]))]), ox, oy)
    path = str(globals().get("file") or "").strip().strip('"')
    key = "murmeli_rivers_{}_{:.0f}_{:.0f}_{:.0f}_{:.0f}".format(
        path, *bb)
    job = sc.sticky.get(key)
    if is_stale(job):
        big = (bb[0] - MARGIN, bb[1] - MARGIN,
               bb[2] + MARGIN, bb[3] + MARGIN)
        for k_ in [k_ for k_ in list(sc.sticky.keys())
                   if str(k_).startswith("murmeli_rivers_")][:-3]:
            sc.sticky.pop(k_, None)

        def load(log, prog):
            return rivers_from_file(path, big, log, prog) if path \
                else rivers_from_tiles(big, log, prog)
        job = start_job(key, "map tiles", load)
    if job["state"] == "running":
        show_progress(job["frac"], job["step"], keep=True)
        out["info"] = "loading: {} ...".format(job["step"])
        return out
    if job["error"]:
        show_message("")
        error("Rivers not loaded: {}".format(job["error"]))
        return out
    for m_ in job["log"]:
        if m_[:1] == "!":
            warn(m_[1:])
            job["part"] = True            # load again later
    lines, water = job["res"]
    if not lines:
        warn("No rivers in this area.")
        out["info"] = "No rivers."
        return out
    show_progress(0.3, "river network")
    zfun = None
    if mesh is not None:
        idx = TriIndex(*mesh_tris(mesh))

        def zfun(xy):
            return idx.height_at((xy - (ox, oy)) / s)
    tol_ = 0.1 if path else 1.5
    net, pos, turned = build_network(lines, water, tol_,
                                     None if path else zfun)
    if path:
        # swissTLM3D has no class 'river': by the order
        for r in net:
            if r["kind"] == "stream" and r["order"] >= 4:
                r["kind"] = "river"

    def mod(P):
        return (np.asarray(P, float)[:, :2] - (ox, oy)) / s
    # ---- cut to the area, largest rivers first
    mo = max(1, get_opt("min_order", 1, int))
    cul = get_opt("culverts", True, bool)
    size = max(hi[0] - lo[0], hi[1] - lo[1])
    rows, into, away = [], [], []

    def edge(p):
        return min(p[0] - lo[0], hi[0] - p[0], p[1] - lo[1],
                   hi[1] - p[1]) < 1e-6 * size + 1e-3 / s
    for r in net:
        if r["order"] < mo or r["kind"] == "lake axis" or (
                r["kind"] == "culvert" and not cul):
            continue
        P = r["P"]
        Q = np.column_stack([mod(P), P[:, 2] / s]) \
            if P.shape[1] > 2 else mod(P)
        for run in clip_line(Q, lo, hi):
            seg = np.hypot(*np.diff(run[:, :2], axis=0).T)
            ln = float(seg.sum()) * s
            if ln < 0.5:
                continue
            rows.append((r["order"], ln, r, run))
            if edge(run[0]):
                into.append((r["order"], ln, r, run))
            if edge(run[-1]):
                away.append((r["order"], ln, run[-1]))
    if not rows:
        warn("No rivers of order {} or more in this area.".format(
            mo))
        out["info"] = "No rivers of this order."
        return out
    rows.sort(key=lambda t: (-t[0], -t[1]))
    into.sort(key=lambda t: (-t[0], -t[1]))
    away.sort(key=lambda t: (-t[0], -t[1]))

    def heights(xy, own=None):
        """Terrain, else the heights of the data, else 0."""
        z = own if own is not None else np.zeros(xy.shape[0])
        if mesh is not None:
            zt = idx.height_at(xy)
            ok = np.isfinite(zt)
            if ok.any():
                k = np.arange(ok.size)
                z = np.interp(k, k[ok], zt[ok]) + 0.05 / s
        return z

    def curve(run):
        xy = run[:, :2]
        if mesh is not None:
            xy = densify(xy, 5.0 / s)
            z = heights(xy)
        else:
            z = heights(xy, run[:, 2] if run.shape[1] > 2 else None)
        return rg.PolylineCurve([rg.Point3d(x, y, h) for (x, y), h
                                 in zip(xy.tolist(), z.tolist())])
    out["rivers"] = [curve(t[3]) for t in rows]
    out["names"] = [t[2]["name"] for t in rows]
    out["orders"] = [t[0] for t in rows]
    out["kinds"] = [t[2]["kind"] for t in rows]
    out["lengths"] = [round(t[1], 1) for t in rows]

    def points(P):
        P = np.array(P, float).reshape(-1, 2)
        ok = ((P >= lo) & (P <= hi)).all(1)
        P = P[ok]
        z = [float(heights(p[None])[0]) for p in P]
        return [rg.Point3d(x, y, h) for (x, y), h in
                zip(P.tolist(), z)]
    n_in, n_out = {}, {}
    for r in net:
        n_out[r["a"]] = n_out.get(r["a"], 0) + 1
        n_in[r["b"]] = n_in.get(r["b"], 0) + 1
    shown = set(q for t in rows for q in (t[2]["a"], t[2]["b"]))
    src = [q for q in shown if not n_in.get(q)]
    con = [q for q in shown if n_in.get(q, 0) > 1]
    out["sources"] = points([mod(pos[q][None])[0] for q in src])
    out["confluences"] = points([mod(pos[q][None])[0]
                                 for q in con])
    cross = []
    for o, _, r, run in into:
        w_ = {"river": 30.0, "canal": 15.0}.get(r["kind"], 8.0)
        half = w_ * (1.5 if o >= 4 else 1.0) / 2.0 / s
        xy = densify(run[:, :2], 2.0 / s)
        k = min(1, xy.shape[0] - 1)
        d = xy[k] - xy[0]
        d = d / (np.hypot(*d) or 1.0)
        c = xy[k]
        q = np.array([-d[1], d[0]])
        ab = np.array([c - q * half, c + q * half])
        ab = np.clip(ab, lo, hi)
        z = heights(np.vstack([c, c]))
        cross.append(rg.PolylineCurve([
            rg.Point3d(x, y, float(z[0])) for x, y in
            ab.tolist()]))
    # ---- mean flow of the rivers that enter (FOEN)
    mon = min(12, max(0, get_opt("month", 0, int)))
    note = []
    if into:
        few = into[:MAX_FLOWS]
        P0, D0 = [], []
        for _, _, r, run in few:
            q = densify(run[:, :2], 20.0 / s)
            k = min(1, q.shape[0] - 1)
            d = q[k] - q[0]
            P0.append(q[k] * s + (ox, oy))
            D0.append(d / (np.hypot(*d) or 1.0))
        fkey = "murmeli_flows_" + "_".join(
            "{:.0f},{:.0f}".format(*p) for p in P0)
        fj = sc.sticky.get(fkey)
        if is_stale(fj):
            for k_ in [k_ for k_ in list(sc.sticky.keys()) if
                       str(k_).startswith("murmeli_flows_")][:-9]:
                sc.sticky.pop(k_, None)
            fj = start_job(fkey, "mean flow", lambda log, prog:
                           mean_flows(P0, D0, log, prog))
        if fj["state"] == "running":
            show_progress(fj["frac"], fj["step"], keep=True)
            out["info"] = "loading: {} ...".format(fj["step"])
            return out
        if fj["error"]:
            remark("Mean flows not loaded ({}): 'discharge' is "
                   "empty.".format(fj["error"]))
        else:
            q = fj["res"] + [None] * (len(into) - len(few))
            out["discharge"] = [0.0 if v is None else
                                round(v[mon], 3) for v in q]
            miss = [t[2]["name"] or t[2]["kind"] for t, v in
                    zip(into, q) if v is None]
            note.append("mean flow: " + (
                "year" if mon == 0 else "month {}".format(mon))
                + ", {} of {} rivers (FOEN MQ-GWN-CH)".format(
                    len(into) - len(miss), len(into)))
            big = [t[2]["name"] or "a river" for t, v in
                   zip(into, q) if v is None and
                   t[2]["kind"] == "river"]
            if big:
                remark("No mean flow for {}: 'discharge' is 0 there. "
                       "The data has no values for catchments over "
                       "500 km2 or partly abroad. Look the river "
                       "up on hydrodaten.admin.ch and set the "
                       "value yourself.".format(", ".join(big[:5])))
            elif miss:
                note.append("no value (0): " + ", ".join(miss[:5]))
    out["inflow"] = cross
    out["outflow"] = [rg.Point3d(
        p[0], p[1], float(heights(p[None, :2])[0]))
        for _, _, p in away]
    show_progress(0.8, "lakes")
    zw = heights if mesh is not None else None
    out["lakes"] = outlines(water, "lake", lo, hi, mod, zw,
                            0.05 / s)
    out["banks"] = outlines(water, "river", lo, hi, mod, zw,
                            0.05 / s)
    tot = sum(t[1] for t in rows) / 1000.0
    named = {}
    for t in rows:
        if t[2]["name"]:
            named[t[2]["name"]] = named.get(t[2]["name"], 0) + t[1]
    big3 = sorted(named, key=lambda k: -named[k])[:5]
    summary("{} reaches, {:.1f} km".format(len(rows), tot))
    info = ["{} reaches, {:.1f} km, order 1-{}".format(
        len(rows), tot, max(t[0] for t in rows)),
        "{} rivers enter, {} leave the area".format(len(into),
                                                    len(away))]
    if big3:
        info.append("longest: " + ", ".join(big3))
    if turned:
        info.append("{} reaches turned to flow downhill".format(
            turned))
    info += [m_ for m_ in job["log"] if m_[:1] != "!"]
    info += note
    info.append("source: swisstopo" + (", FOEN" if note else ""))
    out["info"] = "\n".join(info)
    return out


safe_run(main, "River Network", DESCRIPTIONS)
