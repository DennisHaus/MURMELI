

# ===================================== swisstopo vector tiles
# The base map tiles (ch.swisstopo.base.vt) and what is needed
# to read, clip and join them: Site Plan, River Network, Erosion
# Risk (roads).

BASE_VT = ("https://vectortiles.geo.admin.ch/tiles/"
           "ch.swisstopo.base.vt/v1.0.0/{}/{}/{}.pbf")
# road widths in m, by OpenMapTiles / OSM class
WIDTH = {
    "motorway": 11.0, "trunk": 9.0, "primary": 8.0,
    "secondary": 7.0, "tertiary": 6.0, "minor": 5.0,
    "unclassified": 5.0, "residential": 5.0,
    "living_street": 4.5, "pedestrian": 4.0, "service": 3.5,
    "track": 3.0, "path": 1.5, "footway": 1.5, "cycleway": 2.0,
    "bridleway": 1.5, "steps": 2.0, "trail": 1.0,
}
PATHS = {"track", "path", "footway", "cycleway", "bridleway",
         "steps", "trail"}
STREAM_W = {"river": 10.0, "canal": 8.0, "stream": 1.5,
            "ditch": 1.0, "drain": 1.0}


# ================================================ LV95 <-> WGS84

def wgs84_to_lv95(lon, lat):
    """Rigorous: WGS84 -> CH1903+ datum shift, Bessel, Swiss
    oblique Mercator (swisstopo formulas), a few cm."""
    lon = np.radians(np.asarray(lon, float))
    lat = np.radians(np.asarray(lat, float))
    a1, e21 = 6378137.0, 0.00669437999013
    N = a1 / np.sqrt(1 - e21 * np.sin(lat) ** 2)
    X = N * np.cos(lat) * np.cos(lon) - 674.374
    Y = N * np.cos(lat) * np.sin(lon) - 15.056
    Z = N * (1 - e21) * np.sin(lat) - 405.346
    a, e2 = 6377397.155, 0.006674372230614
    lam = np.arctan2(Y, X)
    p = np.hypot(X, Y)
    phi = np.arctan2(Z, p * (1 - e2))
    for _ in range(6):
        Nb = a / np.sqrt(1 - e2 * np.sin(phi) ** 2)
        phi = np.arctan2(Z + e2 * Nb * np.sin(phi), p)
    e = math.sqrt(e2)
    phi0 = math.radians(46 + 57 / 60.0 + 8.66 / 3600.0)
    lam0 = math.radians(7 + 26 / 60.0 + 22.5 / 3600.0)
    R = a * math.sqrt(1 - e2) / (1 - e2 * math.sin(phi0) ** 2)
    al = math.sqrt(1 + e2 / (1 - e2) * math.cos(phi0) ** 4)
    b0 = math.asin(math.sin(phi0) / al)
    K = (math.log(math.tan(math.pi / 4 + b0 / 2))
         - al * math.log(math.tan(math.pi / 4 + phi0 / 2))
         + al * e / 2 * math.log((1 + e * math.sin(phi0))
                                 / (1 - e * math.sin(phi0))))
    S = (al * np.log(np.tan(np.pi / 4 + phi / 2))
         - al * e / 2 * np.log((1 + e * np.sin(phi))
                               / (1 - e * np.sin(phi))) + K)
    b = 2 * (np.arctan(np.exp(S)) - np.pi / 4)
    l = al * (lam - lam0)
    lb = np.arctan(np.sin(l) / (math.sin(b0) * np.tan(b)
                                + math.cos(b0) * np.cos(l)))
    bb = np.arcsin(math.cos(b0) * np.sin(b)
                   - math.sin(b0) * np.cos(b) * np.cos(l))
    E = R * lb + 2600000.0
    Nn = R / 2 * np.log((1 + np.sin(bb)) / (1 - np.sin(bb))) \
        + 1200000.0
    return E, Nn


def lv95_to_wgs84(e, n):
    """swisstopo approximation (about 1 m), for tile ranges."""
    y = (e - 2600000.0) / 1e6
    x = (n - 1200000.0) / 1e6
    lam = (2.6779094 + 4.728982 * y + 0.791484 * y * x
           + 0.1306 * y * x * x - 0.0436 * y ** 3)
    phi = (16.9023892 + 3.238272 * x - 0.270978 * y * y
           - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3)
    return lam * 100.0 / 36.0, phi * 100.0 / 36.0


# ======================================================= network

def get_url(url, data=None, timeout=90):
    import urllib.request
    import gzip
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": "MURMELI Grasshopper plug-in",
        "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    if b[:2] == b"\x1f\x8b":
        b = gzip.decompress(b)
    return b


def vt_tile(z, x, y):
    """One map tile, from the disk cache or the server, with
    three tries (a slow answer or a dropped connection is
    common with many tiles). -> bytes or None."""
    path = os.path.join(cache_dir(), "vt", "{}_{}_{}.pbf".format(
        z, x, y))
    if os.path.exists(path) and \
            time.time() - os.path.getmtime(path) < 30 * 86400:
        with open(path, "rb") as fh:
            return fh.read()
    for k in range(3):
        try:
            b = get_url(BASE_VT.format(z, x, y), timeout=30)
            d = os.path.dirname(path)
            if not os.path.isdir(d):
                os.makedirs(d)
            with open(path + ".part", "wb") as fh:
                fh.write(b)
            os.replace(path + ".part", path)
            return b
        except Exception as e:
            if getattr(e, "code", None) in (204, 404):
                return b""         # no data here (abroad)
            time.sleep(1.0 + 2.0 * k)
    return None


# ===================================================== MVT (pbf)

def pb_iter(buf):
    """Fields of a protobuf message: (number, wire, value)."""
    i, n = 0, len(buf)
    while i < n:
        key, i = varint(buf, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            v, i = varint(buf, i)
        elif wt == 2:
            ln, i = varint(buf, i)
            v = buf[i:i + ln]
            i += ln
        elif wt == 1:
            v = buf[i:i + 8]
            i += 8
        elif wt == 5:
            v = buf[i:i + 4]
            i += 4
        else:
            raise ValueError("bad protobuf wire type")
        yield f, wt, v


def varint(buf, i):
    r, sh = 0, 0
    while True:
        b = buf[i]
        i += 1
        r |= (b & 0x7F) << sh
        if b < 0x80:
            return r, i
        sh += 7


def packed(buf):
    out, i = [], 0
    while i < len(buf):
        v, i = varint(buf, i)
        out.append(v)
    return out


def pb_value(buf):
    import struct
    for f, wt, v in pb_iter(buf):
        if f == 1:
            return v.decode("utf-8", "replace")
        if f == 2:
            return struct.unpack("<f", v)[0]
        if f == 3:
            return struct.unpack("<d", v)[0]
        if f in (4, 5):
            return v
        if f == 6:
            return (v >> 1) ^ -(v & 1)
        if f == 7:
            return bool(v)
    return None


def mvt_geometry(cmds):
    """-> list of parts, each a list of (x, y) in tile units."""
    parts, cur = [], []
    x = y = 0
    i = 0
    while i < len(cmds):
        c = cmds[i]
        i += 1
        cid, cnt = c & 7, c >> 3
        if cid == 7:
            if cur:
                cur.append(cur[0])
            continue
        for _ in range(cnt):
            dx, dy = cmds[i], cmds[i + 1]
            i += 2
            x += (dx >> 1) ^ -(dx & 1)
            y += (dy >> 1) ^ -(dy & 1)
            if cid == 1:
                if cur:
                    parts.append(cur)
                cur = [(x, y)]
            else:
                cur.append((x, y))
    if cur:
        parts.append(cur)
    return parts


def mvt_decode(buf, want):
    """-> {layer: [(props, type, parts)], ...}, extent."""
    out, ext = {}, 4096
    for f, wt, lay in pb_iter(buf):
        if f != 3:
            continue
        name, keys, vals, feats = None, [], [], []
        for f2, wt2, v in pb_iter(lay):
            if f2 == 1:
                name = v.decode()
            elif f2 == 2:
                feats.append(v)
            elif f2 == 3:
                keys.append(v.decode())
            elif f2 == 4:
                vals.append(pb_value(v))
            elif f2 == 5:
                ext = v
        if name not in want:
            continue
        res = out.setdefault(name, [])
        for ft in feats:
            tags, typ, geo = [], 0, []
            for f3, wt3, v in pb_iter(ft):
                if f3 == 2:
                    tags = packed(v)
                elif f3 == 3:
                    typ = v
                elif f3 == 4:
                    geo = packed(v)
            props = {keys[tags[k]]: vals[tags[k + 1]]
                     for k in range(0, len(tags) - 1, 2)}
            res.append((props, typ, mvt_geometry(geo)))
    return out, ext


def ring_area(P):
    P = np.asarray(P, float)
    return 0.5 * float(np.sum(P[:-1, 0] * P[1:, 1]
                              - P[1:, 0] * P[:-1, 1]))


def mvt_polygons(parts):
    """Rings -> polygons [outer, holes...] (MVT: outer rings
    have positive area in tile units, y down)."""
    polys = []
    for P in parts:
        if len(P) < 4:
            continue
        a = ring_area(P)
        if a > 0:
            polys.append([P])
        elif a < 0 and polys:
            polys[-1].append(P)
    return polys


# ===================================================== clipping

def clip_poly(rings, lo, hi):
    """Polygon (outer ring, holes...) cut to a box, walking
    along the box edge between the pieces, so no zero-width
    bridges appear (Sutherland-Hodgman made those for concave
    shapes like lake shores). -> list of [outer, holes...]."""
    x0, y0 = float(lo[0]), float(lo[1])
    x1, y1 = float(hi[0]), float(hi[1])
    W, H = x1 - x0, y1 - y0
    if W <= 0 or H <= 0:
        return []
    per = 2.0 * (W + H)
    eps = 1e-9 * max(W, H)

    def s_of(p):
        x, y = p
        d = [abs(y - y0), abs(x - x1), abs(y - y1), abs(x - x0)]
        k = int(np.argmin(d))
        if k == 0:
            return x - x0
        if k == 1:
            return W + (y - y0)
        if k == 2:
            return W + H + (x1 - x)
        return 2 * W + H + (y1 - y)

    def outside(p):
        return (p[0] < x0 - eps or p[0] > x1 + eps
                or p[1] < y0 - eps or p[1] > y1 + eps)

    # fast paths: fully inside or fully outside the box
    A0 = np.asarray(rings[0], float)[:, :2]
    lo0, hi0 = A0.min(0), A0.max(0)
    if (hi0[0] < x0 or lo0[0] > x1 or hi0[1] < y0
            or lo0[1] > y1):
        return []
    if (lo0[0] >= x0 and hi0[0] <= x1 and lo0[1] >= y0
            and hi0[1] <= y1):
        res = []
        for k, r in enumerate(rings):
            r = np.asarray(r, float)[:, :2]
            if r.shape[0] < 3:
                continue
            if not (r[0, 0] == r[-1, 0] and r[0, 1] == r[-1, 1]):
                r = np.vstack([r, r[:1]])
            a = 0.5 * float(np.sum(r[:-1, 0] * r[1:, 1]
                                   - r[1:, 0] * r[:-1, 1]))
            if (k == 0) != (a > 0):
                r = r[::-1]
            if k == 0 or res:
                res.append(r)
        return [res] if res else []
    R = []
    for k, r in enumerate(rings):
        r = np.asarray(r, float)[:, :2]
        if r.shape[0] > 1 and np.allclose(r[0], r[-1]):
            r = r[:-1]
        if r.shape[0] < 3:
            continue
        a = 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1)
                               - np.roll(r[:, 0], -1) * r[:, 1]))
        if (k == 0) != (a > 0):
            r = r[::-1]
        R.append(r)
    if not R:
        return []
    whole, chains = [], []
    for r in R:
        n = r.shape[0]
        out_idx = [i for i in range(n) if outside(r[i])]
        if not out_idx:
            whole.append(r)
            continue
        st = out_idx[0]
        cur = None
        for m in range(n):
            a = r[(st + m) % n]
            b = r[(st + m + 1) % n]
            d = b - a
            t0, t1, ok = 0.0, 1.0, True
            for p_, q_ in ((-d[0], a[0] - x0), (d[0], x1 - a[0]),
                           (-d[1], a[1] - y0), (d[1], y1 - a[1])):
                if abs(p_) < 1e-15:
                    if q_ < 0:
                        ok = False
                        break
                    continue
                t = q_ / p_
                if p_ < 0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
                if t0 > t1:
                    ok = False
                    break
            if not ok:
                continue
            A, B = a + t0 * d, a + t1 * d
            if cur is None:
                cur = [A]
            if np.hypot(*(B - cur[-1])) > eps or len(cur) == 1:
                cur.append(B)
            if t1 < 1.0 - 1e-12:
                P = np.array(cur)
                if P.shape[0] >= 2 and np.hypot(
                        *(P[-1] - P[0])) + float(np.sum(np.hypot(
                            *np.diff(P, axis=0).T))) > 10 * eps:
                    chains.append(P)
                cur = None
    res = list(whole)
    if not chains:
        # no crossing: the box edge is either inside the polygon
        # or not (rings inside the box never touch the edge)
        c = np.array([x0 + 1e-6 * W, y0 + 1e-6 * H])
        ins = False
        for r in R:
            ins ^= _pip(c, r)
        if ins:
            res.append(np.array([[x0, y0], [x1, y0], [x1, y1],
                                 [x0, y1]]))
    else:
        sin = [s_of(c[0]) for c in chains]
        sout = [s_of(c[-1]) for c in chains]
        corners = [(0.0, (x0, y0)), (W, (x1, y0)),
                   (W + H, (x1, y1)), (2 * W + H, (x0, y1))]
        used = [False] * len(chains)
        for k0 in range(len(chains)):
            if used[k0]:
                continue
            ring = []
            k = k0
            for _ in range(len(chains) + 1):
                used[k] = True
                ring.append(chains[k])
                so = sout[k]
                # next entry going counter-clockwise along the box
                best, bd = None, None
                for j in range(len(chains)):
                    if used[j] and j != k0:
                        continue
                    dd = (sin[j] - so) % per
                    if bd is None or dd < bd:
                        best, bd = j, dd
                ring.append(np.array([p for s_, p in sorted(
                    ((s_ - so) % per, p) for s_, p in corners)
                    if 0 < s_ < bd], float).reshape(-1, 2))
                if best is None or best == k0:
                    break
                k = best
            P = np.vstack([q for q in ring if q.shape[0]])
            if P.shape[0] >= 3:
                res.append(P)
    # outers (counter-clockwise) and the holes inside them
    outers, holes = [], []
    for r in res:
        a = 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1)
                               - np.roll(r[:, 0], -1) * r[:, 1]))
        if abs(a) < (eps * 10) ** 2:
            continue
        (outers if a > 0 else holes).append(r)
    polys = [[o] for o in outers]
    for h in holes:
        for p in polys:
            if _pip(h.mean(0), p[0]) or _pip(h[0], p[0]):
                p.append(h)
                break
    return [[np.vstack([r, r[:1]]) for r in p] for p in polys]


def _pip(p, r):
    x, y = p
    xs, ys = r[:, 0], r[:, 1]
    xn, yn = np.roll(xs, -1), np.roll(ys, -1)
    c = ((ys > y) != (yn > y)) & (
        x < (xn - xs) * (y - ys) / np.where(yn != ys, yn - ys, 1e-30)
        + xs)
    return bool(np.count_nonzero(c) % 2)


def clip_line(P, lo, hi):
    """Liang-Barsky per segment -> list of polylines."""
    P = np.asarray(P, float)
    runs, cur = [], []
    for a, b in zip(P[:-1], P[1:]):
        d = b - a
        t0, t1 = 0.0, 1.0
        ok = True
        for p_, q_ in ((-d[0], a[0] - lo[0]), (d[0], hi[0] - a[0]),
                       (-d[1], a[1] - lo[1]), (d[1], hi[1] - a[1])):
            if abs(p_) < 1e-15:
                if q_ < 0:
                    ok = False
                    break
                continue
            r = q_ / p_
            if p_ < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                ok = False
                break
        if not ok:
            if len(cur) > 1:
                runs.append(np.array(cur))
            cur = []
            continue
        A, B = a + t0 * d, a + t1 * d
        if cur and np.hypot(*(np.array(cur[-1]) - A)[:2]) > 1e-9:
            if len(cur) > 1:
                runs.append(np.array(cur))
            cur = []
        if not cur:
            cur = [tuple(A)]
        cur.append(tuple(B))
        if t1 < 1.0:
            runs.append(np.array(cur))
            cur = []
    if len(cur) > 1:
        runs.append(np.array(cur))
    return runs


def densify(P, step):
    out = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        k = max(1, int(math.ceil(np.hypot(*(b - a)) / step)))
        t = np.linspace(0, 1, k + 1)[1:, None]
        out.append(a + t * (b - a))
    return np.vstack(out)


def band(P, width, round0=True, round1=True):
    """Polyline -> closed outline at 'width'. Ends are round
    (round0/round1) or cut square across the line."""
    P = np.asarray(P, float)
    keep = np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-6]
    P = P[keep]
    if P.shape[0] < 2:
        return None
    h = width / 2.0
    d = np.diff(P, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    n = np.column_stack([-d[:, 1], d[:, 0]])      # left normal
    nv = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]])
    nv /= np.maximum(np.hypot(nv[:, 0], nv[:, 1]), 1e-12)[:, None]
    ns = np.vstack([n[:1], n])
    cosv = np.abs(np.sum(nv * ns, axis=1))
    k = h / np.maximum(cosv, 0.5)                 # mitre, capped
    L = P + nv * k[:, None]
    R = P - nv * k[:, None]
    t = np.linspace(0, math.pi, 9)[1:-1]
    if round1:
        ae = math.atan2(n[-1, 1], n[-1, 0]) - t
        ce = P[-1] + h * np.column_stack([np.cos(ae), np.sin(ae)])
    else:
        ce = np.zeros((0, 2))
    if round0:
        ab = math.atan2(n[0, 1], n[0, 0]) + math.pi - t
        cb = P[0] + h * np.column_stack([np.cos(ab), np.sin(ab)])
    else:
        cb = np.zeros((0, 2))
    ring = np.vstack([L, ce, R[::-1], cb])
    return np.vstack([ring, ring[:1]])


def joined_ends(runs, tol_):
    """For every line: (start joined, end joined) - True where
    the end touches another line (a junction, or the next piece
    of the same road at a tile seam)."""
    if not runs:
        return []
    from scipy.spatial import cKDTree
    V = np.vstack(runs)
    rid = np.repeat(np.arange(len(runs)), [r.shape[0] for r in runs])
    tree = cKDTree(V)
    out = []
    for k, r in enumerate(runs):
        res = []
        for p in (r[0], r[-1]):
            hits = tree.query_ball_point(p, tol_)
            res.append(any(rid[h] != k for h in hits))
        out.append(tuple(res))
    return out


# ============================================= swisstopo tiles

def vt_class(layer, p, typ):
    """base.vt feature -> (class name or None, width or 0,
    centre-line kind or None)."""
    c = str(p.get("class", ""))
    sc_ = str(p.get("subclass", ""))
    if layer == "building":
        return (None if c == "underground" else "Buildings"), 0, None
    if layer == "water":
        if c in ("river", "canal", "stream"):
            return "Rivers and streams", 0, None
        return "Lakes and ponds", 0, None
    if layer == "landcover":
        if sc_ in ("park", "allotments", "golf_course"):
            return "Gardens and parks", 0, None
        if sc_ in ("orchard", "vineyard", "plant_nursery"):
            return "Orchards and vineyards", 0, None
        if sc_ in ("scrub", "woody_plant"):
            return "Shrubs", 0, None
        return {"farmland": "Field", "grass": "Meadow",
                "wood": "Forest", "wetland": "Wetland",
                "rock": "Rock and scree", "ice": "Glacier"}.get(
                    c), 0, None
    if layer == "landuse":
        if c == "parking":
            return "Roads and squares", 0, None
        if c in ("pitch", "sports", "recreation", "camp_site"):
            return "Gardens and parks", 0, None
        return None, 0, None
    if str(p.get("brunnel", "")) == "tunnel":
        return None, 0, None
    if layer == "waterway":
        if c in ("riverbank", "shoreline",
                 "shoreline_changing_level", "pressurised"):
            return None, 0, None
        wd = p.get("width")
        try:
            wd = float(wd)
        except (TypeError, ValueError):
            wd = STREAM_W.get(c, 1.5)
        return "Rivers and streams", max(wd, 0.5), "Streams"
    if layer == "transportation":
        if c.endswith("_construction") or c.startswith("mask"):
            return None, 0, None
        if typ == 3:
            return "Roads and squares", 0, None
        if c in ("rail", "transit"):
            if sc_ in ("tram", "subway"):
                return None, 0, None
            return "Rail", 4.0, "Rail"
        if sc_ == "steps":
            return "Paths and tracks", 2.0, "Paths"
        if c in PATHS:
            return "Paths and tracks", WIDTH.get(c, 1.5), "Paths"
        if c in WIDTH:
            return "Roads and squares", WIDTH[c], "Roads"
    return None, 0, None


def tile_xy(lon, lat, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) \
        / 2 * n
    return x, y


def vt_load(bb, log, prog=None):
    """Map tiles over the LV95 box bb = (e0, n0, e1, n1).
    -> zoom, [(x, y)], [bytes or None]"""
    corners = [lv95_to_wgs84(e, n) for e in (bb[0], bb[2])
               for n in (bb[1], bb[3])]
    z = 14
    while True:
        xs = [tile_xy(lo, la, z) for lo, la in corners]
        x0 = int(min(x for x, _ in xs))
        x1 = int(max(x for x, _ in xs))
        y0 = int(min(y for _, y in xs))
        y1 = int(max(y for _, y in xs))
        if (x1 - x0 + 1) * (y1 - y0 + 1) <= 225 or z <= 11:
            break
        z -= 1
    if z < 14:
        log.append("large area: swisstopo tiles at zoom {} "
                   "(less detail)".format(z))
    keys = [(tx, ty) for tx in range(x0, x1 + 1)
            for ty in range(y0, y1 + 1)]
    # the tiles are fetched side by side (8 at a time)
    from concurrent.futures import ThreadPoolExecutor
    cnt = [0]

    def get_one(k):
        b_ = vt_tile(z, k[0], k[1])
        cnt[0] += 1
        if prog is not None:
            prog(0.8 * cnt[0] / len(keys), "map tiles {}/{}".format(
                cnt[0], len(keys)))
        return b_
    with ThreadPoolExecutor(4) as ex:
        bufs = list(ex.map(get_one, keys))
    bad = [k for k, b_ in zip(keys, bufs) if b_ is None]
    if len(bad) == len(keys):
        raise ValueError(
            "the swisstopo map server did not answer (no tile of "
            "{} arrived). Check the internet connection, a VPN or "
            "proxy, then press again; tiles that arrived are kept"
            .format(len(keys)))
    if bad:
        log.append("!{} of {} map tiles did not arrive and are "
                   "missing in the plan. Run again to fetch them "
                   "(the others are kept).".format(len(bad),
                                                   len(keys)))
    return z, keys, bufs


def tile_lv95(tx, ty, z, ext, P):
    """Tile units (n, 2) -> LV95 (n, 2)."""
    P = np.asarray(P, float)
    n2 = 2.0 ** z
    lon = (tx + P[:, 0] / ext) / n2 * 360.0 - 180.0
    yy = (ty + P[:, 1] / ext) / n2
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * yy))))
    E, N = wgs84_to_lv95(lon, lat)
    return np.column_stack([E, N])


def swisstopo(bb, log, prog=None):
    """Features in LV95 box bb = (e0, n0, e1, n1)."""
    want = ("building", "water", "landcover", "landuse",
            "waterway", "transportation", "landcover_pt")
    feats = []
    z, keys, bufs = vt_load(bb, log, prog)
    nt = sum(1 for b_ in bufs if b_ is not None)
    for it_, ((tx, ty), buf) in enumerate(zip(keys, bufs)):
        if prog is not None:
            prog(0.8 + 0.2 * it_ / len(keys), "reading tiles")
        if buf is None:
            continue
        lays, ext = mvt_decode(buf, want)
        box = ((0.0, 0.0), (float(ext), float(ext)))
        pend = []                  # (type, class, extra, arrays)
        for lname, items in lays.items():
            for props, typ, parts in items:
                if lname == "landcover_pt":
                    if str(props.get("class")) == "tree":
                        for P in parts:
                            pend.append(("tree", None, None,
                                         [np.asarray(P, float)]))
                    continue
                cls, wd, kind = vt_class(lname, props, typ)
                if cls is None:
                    continue
                if typ == 3:
                    for poly in mvt_polygons(parts):
                        for cp in clip_poly(poly, *box):
                            pend.append(("poly", cls, None, cp))
                elif typ == 2 and wd > 0:
                    for P in parts:
                        for run in clip_line(P, *box):
                            pend.append(("line", cls, (wd, kind),
                                         [run]))
        if not pend:
            continue
        # all coordinates of the tile to LV95 in one go
        arrs = [a_ for _, _, _, A in pend for a_ in A]
        L = np.split(tile_lv95(tx, ty, z, ext, np.vstack(arrs)),
                     np.cumsum([a_.shape[0] for a_ in arrs])[:-1])
        k = 0
        for typ, cls, extra, A in pend:
            got = L[k:k + len(A)]
            k += len(A)
            if typ == "poly":
                feats.append(("poly", cls, None, got))
            else:
                feats.append((typ, cls, extra, got[0]))
    log.append("swisstopo base map: {} tile(s) at zoom {}".format(
        nt, z))
    return feats


def merge(outers, holes, tol_):
    """Boolean union of the outer rings, minus the holes, so
    tile seams and overlapping road pieces disappear. Many
    pieces are joined block by block (about 300 per union), so
    large areas stay fast.
    -> curves or None (then the pieces stay as they are)."""
    if len(outers) < 2:
        return None
    if len(outers) > 400:
        def ctr(c):
            b = c.GetBoundingBox(True)
            return ((b.Min.X + b.Max.X) / 2.0,
                    (b.Min.Y + b.Max.Y) / 2.0)
        co = np.array([ctr(c) for c in outers])
        ch = np.array([ctr(c) for c in holes]) if holes else \
            np.zeros((0, 2))
        lo, hi = co.min(0), co.max(0) + 1e-9
        k = int(math.ceil(math.sqrt(len(outers) / 300.0)))
        bo = np.minimum(((co - lo) / (hi - lo) * k).astype(int),
                        k - 1)
        bh = np.clip(((ch - lo) / (hi - lo) * k).astype(int), 0,
                     k - 1) if ch.shape[0] else ch
        res = []
        for i in range(k):
            for j in range(k):
                so = [c for c, b in zip(outers, bo.tolist())
                      if b == [i, j]]
                if not so:
                    continue
                sh = [c for c, b in zip(holes, bh.tolist())
                      if b == [i, j]] if ch.shape[0] else []
                m = merge(so, sh, tol_) if len(so) > 1 else None
                res += m if m is not None else so + sh
        return res
    try:
        U = rg.Curve.CreateBooleanUnion(outers, tol_)
        if not U:
            return None
        U = list(U)
        if holes:
            res = []
            for u in U:
                D = rg.Curve.CreateBooleanDifference(u, holes, tol_)
                res += list(D) if D else [u]
            U = res
        return U
    except Exception:
        return None
