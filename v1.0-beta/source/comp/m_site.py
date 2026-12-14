

DESCRIPTIONS = {
    "terrain": (
        "Terrain mesh (List Access, optional): sets the area\n"
        "when 'area' is empty, and the heights for 'drape'.\n"
        "Not needed: without it the plan lies flat at 0."),
    "area": (
        "Closed curve or rectangle in the model: the plan\n"
        "covers its bounding box (optional; or use 'browse').\n"
        "'area_out' of swisstopo Download works on its own:\n"
        "it carries its LV95 position, no 'origin' needed."),
    "origin": (
        "LV95 coordinates of the model origin, e.g. the\n"
        "'shift' of the LAS import. Not needed when the model\n"
        "is in LV95 (E 2'xxx'xxx, N 1'xxx'xxx) or the area\n"
        "comes from 'browse' (empty = no shift)."),
    "source": (
        "0 = swisstopo base map: swissTLM3D and the buildings\n"
        "    of the official survey (default)\n"
        "1 = OpenStreetMap\n"
        "2 = swisstopo, and OpenStreetMap for the classes\n"
        "    swisstopo has nothing of (often gardens, trees)"),
    "drape": (
        "True = outlines draped on the terrain.\n"
        "False = flat at the lowest point, for a plan\n"
        "(default)."),
    "crown": "Crown diameter of single trees in m (default 6).",
    "layer": "Parent layer for 'bake' (default 'Site plan').",
    "bake": (
        "Connect a Button: bakes outlines and solid hatches\n"
        "into one Rhino layer per class."),
    "outlines": (
        "Closed outlines per class (tree, one branch per\n"
        "class in the order of 'names', bottom to top)."),
    "names": "Class of every branch of 'outlines'.",
    "colors": "Colour of every class (for Custom Preview).",
    "centrelines": (
        "Centre lines of roads, paths, rail and streams\n"
        "(tree, branches in this order)."),
    "browse": (
        "Connect a Button: choose the area on the swisstopo\n"
        "map in your default web browser (1 km grid shown).\n"
        "No terrain or model needed; the plan is placed with\n"
        "the lower left kilometre corner at the origin (see\n"
        "'shift'), or at 'origin' if given."),
    "area_out": "The area of the plan as a rectangle in the model.",
    "shift": (
        "Suggested model origin in LV95: the lower left\n"
        "kilometre corner of the area (or 'origin', when it\n"
        "is given). Nothing is moved by default. Connect it to\n"
        "'origin' here and of the imports to work near 0/0:\n"
        "steadier display and more reliable Rhino commands\n"
        "than at 2'600'000 / 1'200'000."),
}
LAYER_DESC = {
    "buildings": "Buildings (footprints).",
    "roof_lines": (
        "Roof lines (ridges, hips, valleys, eaves) when\n"
        "'roof_plan' is True."),
    "paths": "Paths and tracks.",
    "trees": "Single trees as crown circles.",
    "rail": "Railway lines.",
    "roads": "Roads and squares.",
    "shrubs": "Shrubs and bushes.",
    "rivers": "Rivers and streams (at their width).",
    "lakes": "Lakes and ponds.",
    "forest": "Forest.",
    "glacier": "Glacier.",
    "rock": "Rock and scree.",
    "wetland": "Wetland.",
    "orchards": "Orchards and vineyards.",
    "gardens": "Gardens, parks and sports grounds.",
    "meadow": "Meadow and grass.",
    "field": "Fields (farmland).",
    "other": (
        "The whole area as the bottom layer (the paper): it\n"
        "fills every gap between the other layers (squares,\n"
        "yards, unmapped ground)."),
    "contours": "Contour lines when 'contour' is set.",
    "tree_points": (
        "Centre of every single tree, e.g. for Symbols\n"
        "'places' (with 'trees' the symbols also take the\n"
        "crown size)."),
}
for _k, _v in LAYER_DESC.items():
    if _k not in ("roof_lines", "contours", "tree_points"):
        LAYER_DESC[_k] = _v + (
            "\nOutlines, or flat surfaces when 'fill' is True.")
DESCRIPTIONS.update(LAYER_DESC)
DESCRIPTIONS.update({
    "roof_plan": (
        "False = figure-ground plan (Schwarzplan): buildings\n"
        "as black areas (default).\n"
        "True = roof plan (Dachaufsicht): light roofs with\n"
        "their roof lines (ridges, hips, valleys, eaves) from\n"
        "swissBUILDINGS3D, downloaded once per 1 km tile\n"
        "(can be large in towns; up to about 5 x 5 km)."),
    "fill": (
        "True = every layer as flat surfaces (with holes)\n"
        "instead of outlines, e.g. for Custom Preview or\n"
        "Pattern Fill. Default False."),
    "contour": (
        "Contour interval in model units (0 = none, default).\n"
        "From the terrain if one is connected, otherwise from\n"
        "swissALTI3D (2 m grid, downloaded once per tile)."),
})
OUTPUT_NAMES = ["buildings", "roof_lines", "paths", "trees",
                "tree_points", "rail", "roads", "shrubs", "rivers",
                "lakes", "forest", "glacier", "rock", "wetland",
                "orchards", "gardens", "meadow", "field", "other",
                "contours", "outlines", "names", "colors",
                "centrelines", "area_out", "shift", "info"]
# drawing order, bottom to top: name, colour, output
CLASSES = [
    ("Other", (226, 233, 212), "other"),
    ("Field", (240, 232, 206), "field"),
    ("Meadow", (224, 232, 202), "meadow"),
    ("Gardens and parks", (206, 224, 184), "gardens"),
    ("Orchards and vineyards", (216, 222, 176), "orchards"),
    ("Wetland", (202, 222, 214), "wetland"),
    ("Rock and scree", (216, 212, 206), "rock"),
    ("Glacier", (234, 242, 248), "glacier"),
    ("Forest", (128, 156, 118), "forest"),
    ("Lakes and ponds", (156, 192, 222), "lakes"),
    ("Rivers and streams", (140, 182, 216), "rivers"),
    ("Shrubs", (172, 194, 152), "shrubs"),
    ("Roads and squares", (196, 196, 196), "roads"),
    ("Rail", (128, 128, 128), "rail"),
    ("Paths and tracks", (214, 214, 214), "paths"),
    ("Buildings", (40, 40, 42), "buildings"),
]
TREES_AFTER = "Rail"           # trees are drawn above the rail
ROOF_FILL = (236, 234, 230)    # Dachaufsicht: light roofs
CI = {n: k for k, (n, _, _) in enumerate(CLASSES)}
LINE_KINDS = ["Roads", "Paths", "Rail", "Streams"]
BASE_VT = ("https://vectortiles.geo.admin.ch/tiles/"
           "ch.swisstopo.base.vt/v1.0.0/{}/{}/{}.pbf")
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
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
    err = None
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
            err = e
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
        if cur and np.hypot(*(np.array(cur[-1]) - A)) > 1e-9:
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


def swisstopo(bb, log, prog=None):
    """Features in LV95 box bb = (e0, n0, e1, n1)."""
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
    want = ("building", "water", "landcover", "landuse",
            "waterway", "transportation", "landcover_pt")
    feats = []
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
    nt = len(keys) - len(bad)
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
        P = np.vstack(arrs)
        n2 = 2.0 ** z
        lon = (tx + P[:, 0] / ext) / n2 * 360.0 - 180.0
        yy = (ty + P[:, 1] / ext) / n2
        lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * yy))))
        E, N = wgs84_to_lv95(lon, lat)
        L = np.split(np.column_stack([E, N]),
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


# ============================================= OpenStreetMap

def osm_class(t, area):
    """OSM tags -> (class, width, kind) like vt_class."""
    if t.get("tunnel") in ("yes", "culvert", "building_passage") \
            or t.get("location") == "underground":
        return None, 0, None
    b = t.get("building")
    if b and b != "no" and area:
        return "Buildings", 0, None
    lu, na = t.get("landuse"), t.get("natural")
    le = t.get("leisure")
    if area:
        if lu in ("farmland",):
            return "Field", 0, None
        if lu in ("meadow", "grass", "village_green") or \
                na == "grassland":
            return "Meadow", 0, None
        if lu in ("orchard", "vineyard", "plant_nursery"):
            return "Orchards and vineyards", 0, None
        if lu in ("allotments", "recreation_ground") or le in (
                "park", "garden", "playground", "pitch",
                "golf_course", "sports_centre"):
            return "Gardens and parks", 0, None
        if lu == "forest" or na == "wood":
            return "Forest", 0, None
        if na in ("scrub", "heath"):
            return "Shrubs", 0, None
        if na == "wetland":
            return "Wetland", 0, None
        if na in ("bare_rock", "scree", "shingle"):
            return "Rock and scree", 0, None
        if na == "glacier":
            return "Glacier", 0, None
        if t.get("waterway") == "riverbank" or (
                na == "water" and t.get("water") in (
                    "river", "canal", "stream", "oxbow")):
            return "Rivers and streams", 0, None
        if na == "water" or lu in ("basin", "reservoir"):
            return "Lakes and ponds", 0, None
        if t.get("amenity") == "parking" or \
                t.get("area:highway") or (
                    t.get("highway") and t.get("area") == "yes"):
            return "Roads and squares", 0, None
        if t.get("place") == "square":
            return "Roads and squares", 0, None
        return None, 0, None
    wd = None
    try:
        wd = float(str(t.get("width", "")).split()[0])
    except (ValueError, IndexError):
        pass
    ww = t.get("waterway")
    if ww in STREAM_W:
        return "Rivers and streams", wd or STREAM_W[ww], "Streams"
    rw = t.get("railway")
    if rw in ("rail", "narrow_gauge", "light_rail"):
        return "Rail", 4.0, "Rail"
    hw = t.get("highway")
    if hw:
        base = hw.replace("_link", "")
        if base in PATHS:
            return "Paths and tracks", wd or WIDTH.get(base, 1.5), \
                "Paths"
        if base in WIDTH:
            return "Roads and squares", wd or WIDTH[base], "Roads"
    return None, 0, None


def join_ways(ways):
    """Member ways -> closed rings (lists of (lon, lat))."""
    ways = [list(w) for w in ways if len(w) > 1]
    rings = []
    while ways:
        cur = ways.pop(0)
        changed = True
        while cur[0] != cur[-1] and changed:
            changed = False
            for k, w in enumerate(ways):
                if w[0] == cur[-1]:
                    cur += w[1:]
                elif w[-1] == cur[-1]:
                    cur += w[::-1][1:]
                elif w[-1] == cur[0]:
                    cur = w[:-1] + cur
                elif w[0] == cur[0]:
                    cur = w[::-1][:-1] + cur
                else:
                    continue
                ways.pop(k)
                changed = True
                break
        if cur[0] == cur[-1] and len(cur) > 3:
            rings.append(cur)
    return rings


def overpass_query(bb):
    corners = [lv95_to_wgs84(e, n) for e in (bb[0], bb[2])
               for n in (bb[1], bb[3])]
    s_ = min(la for _, la in corners) - 0.0005
    n_ = max(la for _, la in corners) + 0.0005
    w_ = min(lo for lo, _ in corners) - 0.0005
    e_ = max(lo for lo, _ in corners) + 0.0005
    b = "({:.6f},{:.6f},{:.6f},{:.6f})".format(s_, w_, n_, e_)
    keys = ["building", "landuse", "natural", "leisure",
            "waterway", "highway", "railway", "amenity",
            "area:highway", "place"]
    q = "[out:json][timeout:90];("
    for k in keys:
        q += 'way["{}"]{};'.format(k, b)
        q += 'relation["{}"]["type"="multipolygon"]{};'.format(k, b)
    q += 'node["natural"="tree"]{};'.format(b)
    q += ");out geom;"
    return q


def overpass_get(bb):
    import json
    import urllib.parse
    data = urllib.parse.urlencode(
        {"data": overpass_query(bb)}).encode()
    err = None
    for url in OVERPASS:
        try:
            return json.loads(get_url(url, data).decode("utf-8"))
        except Exception as e:
            err = e
    raise ValueError("Overpass not reachable ({})".format(err))


def osm(bb, log, prog=None):
    # large areas are asked in blocks of at most 2.5 x 2.5 km
    # (Overpass refuses or times out on big requests)
    nb_x = int(math.ceil((bb[2] - bb[0]) / 2500.0))
    nb_y = int(math.ceil((bb[3] - bb[1]) / 2500.0))
    seen, elems = set(), []
    for i in range(nb_x):
        for j in range(nb_y):
            sub = (bb[0] + i * (bb[2] - bb[0]) / nb_x,
                   bb[1] + j * (bb[3] - bb[1]) / nb_y,
                   bb[0] + (i + 1) * (bb[2] - bb[0]) / nb_x,
                   bb[1] + (j + 1) * (bb[3] - bb[1]) / nb_y)
            if prog is not None:
                prog((i * nb_y + j) / float(nb_x * nb_y),
                     "OpenStreetMap {}/{}".format(i * nb_y + j + 1,
                                                  nb_x * nb_y))
            for el in overpass_get(sub).get("elements", []):
                key = (el.get("type"), el.get("id"))
                if key in seen and key[1] is not None:
                    continue
                seen.add(key)
                elems.append(el)
    if nb_x * nb_y > 1:
        log.append("OpenStreetMap asked in {} blocks".format(
            nb_x * nb_y))
    js = {"elements": elems}

    def to_lv(ll):
        A = np.array(ll, float)
        E, N = wgs84_to_lv95(A[:, 0], A[:, 1])
        return np.column_stack([E, N])
    feats = []
    for el in js.get("elements", []):
        t = el.get("tags") or {}
        if el["type"] == "node":
            if t.get("natural") == "tree":
                d = None
                try:
                    d = float(str(t.get("diameter_crown", ""))
                              .split()[0])
                except (ValueError, IndexError):
                    pass
                feats.append(("tree", None, d,
                              to_lv([(el["lon"], el["lat"])])))
            continue
        if el["type"] == "way":
            ll = [(q["lon"], q["lat"]) for q in el.get(
                "geometry", [])]
            if len(ll) < 2:
                continue
            closed = ll[0] == ll[-1] and len(ll) > 3
            lin = t.get("highway") or t.get("railway") or \
                t.get("waterway") in STREAM_W
            area = closed and (not lin or t.get("area") == "yes"
                               or bool(t.get("area:highway")))
            cls, wd, kind = osm_class(t, area)
            if cls is None:
                continue
            if area:
                feats.append(("poly", cls, None, [to_lv(ll)]))
            elif wd:
                feats.append(("line", cls, (wd, kind), to_lv(ll)))
            continue
        if el["type"] == "relation":
            cls, _, _ = osm_class(t, True)
            if cls is None:
                continue
            outer, inner = [], []
            for m in el.get("members", []):
                g_ = m.get("geometry")
                if m.get("type") != "way" or not g_:
                    continue
                ll = [(q["lon"], q["lat"]) for q in g_]
                (inner if m.get("role") == "inner"
                 else outer).append(ll)
            rings_o = join_ways(outer)
            rings_i = [to_lv(r) for r in join_ways(inner)]
            for ro in rings_o:
                P = to_lv(ro)
                holes = [h for h in rings_i
                         if inside(h[0], P)]
                feats.append(("poly", cls, None, [P] + holes))
    log.append("OpenStreetMap: {} elements".format(
        len(js.get("elements", []))))
    return feats


def inside(p, P):
    x, y = p
    xs, ys = P[:, 0], P[:, 1]
    c = ((ys[:-1] > y) != (ys[1:] > y)) & (
        x < (xs[1:] - xs[:-1]) * (y - ys[:-1])
        / np.where(ys[1:] != ys[:-1], ys[1:] - ys[:-1], 1e-12)
        + xs[:-1])
    return bool(np.count_nonzero(c) % 2)


# ======================================================= Rhino

def densify(P, step):
    out = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        k = max(1, int(math.ceil(np.hypot(*(b - a)) / step)))
        t = np.linspace(0, 1, k + 1)[1:, None]
        out.append(a + t * (b - a))
    return np.vstack(out)


def to_curve(P, zfun, step):
    if zfun is not None:
        P = densify(P, step)
        z = zfun(P)
    else:
        z = np.zeros(P.shape[0])
    return rg.PolylineCurve([rg.Point3d(x, y, h) for (x, y), h in
                             zip(P.tolist(), z.tolist())])


def lift(c, zfun, step, tol_):
    """Merged flat curve -> at the plan height or draped."""
    if zfun is None:
        return c
    ok, pl = c.TryGetPolyline()
    if not ok:
        pc = c.ToPolyline(0, 0, 0.0, 0.0, 0.0, tol_, 0.0,
                          step if step < 1e8 else 0.0, True)
        pl = pc.ToPolyline() if pc is not None else None
    if pl is None:
        return c
    P = np.array([[q.X, q.Y] for q in pl])
    return to_curve(P, zfun, step)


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


def bake_all(groups, parent):
    """One layer per group, bottom to top, with outlines and
    solid hatches (baked in drawing order, so the upper layers
    lie on top)."""
    doc_ = Rhino.RhinoDoc.ActiveDoc
    if doc_ is None:
        raise ValueError("no Rhino document")

    def layer_(name, rgb, par=None):
        full = (parent + "::" + name) if par is not None else name
        idx = doc_.Layers.FindByFullPath(full, -1)
        if idx < 0:
            L = Rhino.DocObjects.Layer()
            L.Name = name
            L.Color = sd.Color.FromArgb(*rgb)
            if par is not None:
                L.ParentLayerId = doc_.Layers[par].Id
            idx = doc_.Layers.Add(L)
        return idx
    top = layer_(parent, (0, 0, 0))
    hp = doc_.HatchPatterns.FindName("Solid")
    hidx = hp.Index if hp is not None else 0
    t_ = doc_.ModelAbsoluteTolerance
    n = 0
    # layers are made top first, so the layer panel reads like
    # the plan (buildings at the top, the background at the
    # bottom); the objects get a draw order that puts the upper
    # layers in front
    live = [gr for gr in groups if gr["crvs"] or gr.get("lines")]
    lidx = {}
    for gr in reversed(live):
        lidx[gr["name"]] = layer_(gr["name"], gr["fill"], top)
    for order, gr in enumerate(live):
        li = lidx[gr["name"]]
        at = Rhino.DocObjects.ObjectAttributes()
        at.LayerIndex = li
        try:
            at.DisplayOrder = order + 1
        except Exception:
            pass
        for u in gr["units"]:
            for h in rg.Hatch.Create(u, hidx, 0.0, 1.0, t_) or []:
                doc_.Objects.AddHatch(h, at)
        al = Rhino.DocObjects.ObjectAttributes()
        al.LayerIndex = li
        try:
            al.DisplayOrder = order + 1
        except Exception:
            pass
        if gr.get("line") is not None:
            al.ColorSource = Rhino.DocObjects.ObjectColorSource \
                .ColorFromObject
            al.ObjectColor = sd.Color.FromArgb(*gr["line"])
        for c in gr["crvs"] + gr.get("lines", []):
            doc_.Objects.AddCurve(c, al)
            n += 1
    doc_.Views.Redraw()
    return n


def start_load(jkey, src, bb, want_dem, want_roof):
    """Background job: map tiles (swisstopo / OSM) and, if
    needed, the swissALTI3D and swissBUILDINGS3D files."""
    import threading
    import scriptcontext as sc
    comp = ghenv.Component
    job = {"state": "running", "frac": 0.0, "step": "map tiles",
           "feats": None, "log": [], "warn": [], "error": None}
    sc.sticky[jkey] = job

    def poke():
        def rerun():
            try:
                comp.ExpireSolution(True)
            except Exception:
                pass
        Rhino.RhinoApp.InvokeOnUiThread(System.Action(rerun))

    def prog(f, step):
        job["frac"] = f
        job["step"] = step

    def ticker():
        while job["state"] == "running":
            time.sleep(1.5)
            poke()

    def work():
        try:
            n_extra = int(want_dem) + int(want_roof)
            share = 1.0 / (1 + n_extra)
            log = job["log"]

            def p_map(f, step):
                prog(f * share, step)
            if src == 1:
                feats = osm(bb, log, p_map)
            else:
                feats = swisstopo(bb, log, p_map)
                if src == 2:
                    have = {f[1] if f[0] != "tree" else "tree"
                            for f in feats}
                    extra = [f for f in osm(bb, log) if (
                        f[1] if f[0] != "tree" else "tree")
                        not in have]
                    log.append("OSM added {} features".format(
                        len(extra)))
                    feats = feats + extra
            job["warn"] += [l[1:] for l in log if l[:1] == "!"]
            job["log"] = [l for l in log if l[:1] != "!"]
            k = 1
            for want, coll, pref, name in (
                    (want_dem, "ch.swisstopo.swissalti3d",
                     ("_2_2056_5728.xyz.zip",), "heights"),
                    (want_roof, "ch.swisstopo.swissbuildings3d_2",
                     (".dxf.zip", ".dxf"), "buildings 3D")):
                if not want:
                    continue
                try:
                    pad = 10.0 if name == "heights" else 0.0
                    tiles = stac_newest(coll, bb[0] - pad,
                                        bb[1] - pad, bb[2] + pad,
                                        bb[3] + pad)
                    if name == "buildings 3D" and len(tiles) > 25:
                        tiles = {}
                    items = sorted(tiles.items())
                    for i, (t, (y, it)) in enumerate(items):
                        prog(share * (k + i / float(len(items))),
                             "{} {}/{}".format(name, i + 1,
                                               len(items)))
                        href = pick_asset(it, pref)
                        if href is not None:
                            cached_tile(href)
                except Exception as e:
                    job["warn"].append("{} not loaded: {}".format(
                        name, e))
                k += 1
            job["feats"] = feats
        except Exception as e:
            job["error"] = str(e)
        job["frac"] = 1.0
        job["state"] = "done"
        poke()

    threading.Thread(target=work, daemon=True).start()
    threading.Thread(target=ticker, daemon=True).start()


# ======================================================== main

def model_box(log):
    """Plan box in model units, the terrain (or None) and the
    LV95 origin stored on the area curve (or None)."""
    crvs = [c for c in load_curves("area")]
    mesh = load_surface("terrain")
    lo = hi = None
    tag = lv95_tag(crvs)
    if crvs:
        bbs = [c.GetBoundingBox(True) for c in crvs]
        lo = (min(b.Min.X for b in bbs), min(b.Min.Y for b in bbs))
        hi = (max(b.Max.X for b in bbs), max(b.Max.Y for b in bbs))
    elif mesh is not None:
        b = mesh.GetBoundingBox(True)
        lo, hi = (b.Min.X, b.Min.Y), (b.Max.X, b.Max.Y)
    return lo, hi, mesh, tag


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    import scriptcontext as sc
    log = []
    s = m_per_unit()
    org = load_points("origin")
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
    lo, hi, mesh, tag = model_box(log)
    if lo is None and ext is not None:
        # area from the map, no model needed
        ox, oy = (org[0].X, org[0].Y) if org else (0.0, 0.0)
        lo = ((ext[0] - ox) / s, (ext[1] - oy) / s)
        hi = ((ext[2] - ox) / s, (ext[3] - oy) / s)
    elif lo is None:
        remark("Draw an area, connect a terrain, or press "
               "'browse' to choose the area on the map.")
        out["info"] = "No area."
        return out
    elif org:
        ox, oy = org[0].X, org[0].Y
    elif tag is not None:
        # area_out of swisstopo Download (or of a Site Plan)
        ox, oy = tag
    elif 2.4e6 < lo[0] * s < 2.9e6 and 1.0e6 < lo[1] * s < 1.4e6:
        ox = oy = 0.0
    else:
        error("Give 'origin' (LV95 of the model origin, e.g. the "
              "'shift' of the LAS import), work in LV95, or "
              "choose the area with 'browse'.")
        out["info"] = "No origin."
        return out
    out["shift"] = suggested_shift(org, ox, oy, ox + lo[0] * s,
                                   oy + lo[1] * s)
    out["area_out"] = tag_lv95(rg.PolylineCurve([
        rg.Point3d(x, y, 0.0) for x, y in
        ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]),
         (lo[0], hi[1]), (lo[0], lo[1]))]), ox, oy)
    bb = (ox + lo[0] * s, oy + lo[1] * s,
          ox + hi[0] * s, oy + hi[1] * s)
    if not (2.4e6 < bb[0] < 2.9e6 and 1.0e6 < bb[1] < 1.4e6):
        error("The area is not in Switzerland (LV95 {:.0f}, {:.0f})"
              ". Check 'origin'.".format(bb[0], bb[1]))
        return out
    src = min(2, max(0, get_opt("source", 0, int)))
    key = "murmeli_site_{}_{:.0f}_{:.0f}_{:.0f}_{:.0f}".format(
        src, *bb)
    feats = sc.sticky.get(key)
    if feats is None:
        # map data (and the files for contours / roof lines) are
        # loaded in the background, with a progress bar under the
        # component; Rhino stays usable
        jkey = key + "_job"
        job = sc.sticky.get(jkey)
        cstep_ = get_opt("contour", 0.0, float)
        want_dem = cstep_ > 0 and mesh is None
        want_roof = get_opt("roof_plan", False, bool)
        if job is None or job["state"] == "shown":
            start_load(jkey, src, bb, want_dem, want_roof)
            job = sc.sticky.get(jkey)
        if job["state"] == "running":
            show_progress(job["frac"], job["step"], keep=True)
            out["info"] = "loading: {} ...".format(job["step"])
            return out
        job["state"] = "shown"
        for m_ in job["warn"]:
            warn(m_)
        if job["error"]:
            show_message("")
            error("Map data not loaded: {}".format(job["error"]))
            return out
        feats = job["feats"]
        log += job["log"]
        sc.sticky[key] = feats
    else:
        log.append("map data from the cache")
    show_progress(0.0, "building the layers")
    # ---- to model units, clipped to the box
    def mod(P):
        P = np.asarray(P, float)
        return np.column_stack([(P[:, 0] - ox) / s,
                                (P[:, 1] - oy) / s])
    polys = {n: [] for n, _, _ in CLASSES}
    cl = {k: [] for k in LINE_KINDS}
    lines_ = []
    pts = []
    crown = max(0.5, get_opt("crown", 6.0, float))
    for typ, cls, extra, geo in feats:
        if typ == "tree":
            p = mod(geo)[0]
            if lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1]:
                pts.append((p, (extra or crown) / 2.0 / s))
        elif typ == "poly":
            if cls not in polys:
                cls = old_class(cls)
            polys[cls] += clip_poly([mod(r) for r in geo], lo, hi)
        else:
            wd, kind = extra
            if cls not in polys:
                cls = old_class(cls)
            for run in clip_line(mod(geo), lo, hi):
                cl[kind].append(run)
                lines_.append((cls, wd / s, run))
    # roads, paths, rail and streams as bands: flat ends where a
    # line really ends (or is cut by the area), round only where
    # it meets another line (fills the corner of the junction)
    conn = joined_ends([r for _, _, r in lines_], 1.0 / s)
    for (cls, wd, run), (c0, c1) in zip(lines_, conn):
        b_ = band(run, wd, c0, c1)
        if b_ is not None:
            polys[cls] += clip_poly([b_], lo, hi)
    show_progress(0.4, "bands and outlines")
    # ---- 'Other': the whole area as the bottom layer (paper),
    # so every gap between the other layers is filled, with an
    # exact outline (no raster steps)
    polys["Other"] = [[np.array([[lo[0], lo[1]], [hi[0], lo[1]],
                                 [hi[0], hi[1]], [lo[0], hi[1]],
                                 [lo[0], lo[1]]])]]
    # ---- heights
    zfun = None
    step = 2.0 / s
    fill = get_opt("fill", False, bool)
    drape = get_opt("drape", False, bool) and not fill
    if fill and get_opt("drape", False, bool):
        remark("'fill' gives flat surfaces; 'drape' is ignored.")
    if mesh is not None:
        V, T = mesh_tris(mesh)
        idx = TriIndex(V, T)
        zmin = float(V[:, 2].min())
        if drape:
            def zfun(P):
                z = idx.height_at(P)
                return np.where(np.isnan(z), zmin, z) + 0.05 / s
        else:
            def zfun(P):
                return np.full(P.shape[0], zmin)
            step = 1e9
    z_plan = float(zfun(np.zeros((1, 2)))[0]) if (
        zfun is not None and not drape) else 0.0
    roof_plan = get_opt("roof_plan", False, bool)
    t_ = tol()
    groups, names, cols, branches = [], [], [], []
    stat = []
    per_out = {}
    for name, rgb, oname in CLASSES:
        pl = polys[name]
        flat_o = [to_curve(p[0], None, step) for p in pl]
        flat_h = [to_curve(h, None, step) for p in pl
                  for h in p[1:]]
        m = merge(flat_o, flat_h, t_) if pl else None
        if m is not None:
            flat = m
            crvs = [lift(c, zfun, step, t_) for c in m]
            units = [crvs]
        else:
            flat = flat_o + flat_h
            crvs, units = [], []
            for p in pl:
                u = [to_curve(r, zfun, step) for r in p]
                crvs += u
                units.append(u)
        fill_rgb, line_rgb = rgb, None
        if name == "Buildings":
            if roof_plan:
                fill_rgb, line_rgb = ROOF_FILL, (40, 40, 42)
            else:
                fill_rgb = (0, 0, 0)
        groups.append({"name": name, "fill": fill_rgb,
                       "line": line_rgb, "crvs": crvs,
                       "units": units})
        names.append(name)
        cols.append(sd.Color.FromArgb(*fill_rgb))
        branches.append(crvs)
        per_out[oname] = planar(flat, z_plan, t_) if fill else crvs
        if crvs and name != "Other":
            stat.append("{} {}".format(name, len(pl)))
        if name == TREES_AFTER:
            groups.append(None)          # trees go here
    # ---- single trees
    trees = []
    a = np.linspace(0, 2 * math.pi, 33)
    for p, r in pts:
        P = np.column_stack([p[0] + r * np.cos(a),
                             p[1] + r * np.sin(a)])
        trees.append(to_curve(P, zfun, 1e9 if zfun is None
                              else step))
    k = groups.index(None)
    groups[k] = {"name": "Trees", "fill": (98, 128, 90),
                 "line": None, "crvs": trees,
                 "units": [[c] for c in trees]}
    per_out["trees"] = planar(trees, z_plan, t_) if fill else trees
    per_out["tree_points"] = [
        rg.Point3d(float(p[0]), float(p[1]), float(
            zfun(np.array([p]))[0]) if zfun is not None else 0.0)
        for p, r in pts]
    show_progress(0.7, "trees and roof lines")
    # ---- roof lines (Dachaufsicht)
    roofs = []
    if roof_plan:
        try:
            roofs = roof_lines(lo, hi, ox, oy, s, zfun, step, log)
        except Exception as e:
            warn("No roof lines: {}".format(e))
        gb = [g_ for g_ in groups if g_["name"] == "Buildings"][0]
        gb["lines"] = roofs
    per_out["roof_lines"] = roofs
    show_progress(0.85, "contour lines")
    # ---- contour lines
    cstep = get_opt("contour", 0.0, float)
    cmin, cmaj = [], []
    if cstep > 0:
        try:
            cmin, cmaj = plan_contours(mesh, lo, hi, ox, oy, s,
                                       cstep, drape, z_plan, log)
        except Exception as e:
            warn("No contour lines: {}".format(e))
        groups.insert(0, {"name": "Contours", "fill": (150, 120, 90),
                          "line": None, "crvs": [],
                          "units": [], "lines": cmin + cmaj})
    per_out["contours"] = cmin + cmaj
    for k_, v in per_out.items():
        out[k_] = v
    out["outlines"] = tree_of(branches)
    out["names"] = names
    out["colors"] = cols
    out["centrelines"] = tree_of([[to_curve(P, zfun, step)
                                   for P in cl[k]]
                                  for k in LINE_KINDS])
    lines = []
    if get_opt("bake", False, bool):
        show_progress(0.95, "baking")
        parent = str(globals().get("layer") or "").strip() or \
            "Site plan"
        try:
            nb = bake_all(groups, parent)
            lines.append("baked {} curves into '{}'".format(
                nb, parent))
        except Exception as e:
            error("Bake failed: {}".format(e))
    summary("{} lines, {:.1f} x {:.1f} km".format(
        sum(len(b_) for b_ in branches) + len(trees),
        (bb[2] - bb[0]) / 1000.0, (bb[3] - bb[1]) / 1000.0))
    out["info"] = "\n".join(
        log + ["area {:.0f} x {:.0f} m".format(
            bb[2] - bb[0], bb[3] - bb[1]),
            ", ".join(stat) or "no features in the area",
            "{} single trees".format(len(trees)),
            "buildings: " + (
                "roof plan (Dachaufsicht), {} roof lines".format(
                    len(roofs)) if roof_plan else
                "figure-ground (Schwarzplan)")]
        + (["{} contour lines".format(len(cmin) + len(cmaj))]
           if cstep > 0 else []) + lines +
        ["time: {:.1f} s".format(time.time() - T0)])
    return out


def old_class(cls):
    """Cached data from an older version: 'Water' -> lakes."""
    return "Lakes and ponds" if cls == "Water" else "Other"


def planar(crvs, z, tol_):
    """Closed curves -> flat surfaces (holes become holes)."""
    if not crvs:
        return []
    try:
        xf = rg.Transform.PlanarProjection(
            rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis))
        flat = []
        for c in crvs:
            d = c.DuplicateCurve()
            d.Transform(xf)
            flat.append(d)
        b = rg.Brep.CreatePlanarBreps(flat, tol_)
        return list(b) if b else []
    except Exception:
        return []


# ================================================= roof lines

def read_dxf(path):
    """Geometry of a DXF, read into a hidden document (m)."""
    tmp = Rhino.RhinoDoc.CreateHeadless(None)
    try:
        tmp.ModelUnitSystem = Rhino.UnitSystem.Meters
        if not tmp.Import(path):
            raise IOError("import failed")
        return [o.Geometry.Duplicate() for o in tmp.Objects
                if o.Geometry is not None]
    finally:
        tmp.Dispose()


def roof_edges(V, T, weld, angle=10.0):
    """Roof lines of building meshes: the edges where two roof
    faces meet at an angle (ridge, hip, valley) and the edges
    of the roof (eaves). Flat diagonals are left out.
    -> (k, 2, 2) segments in plan."""
    key = np.round(V / weld).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True,
                              return_inverse=True)
    inv = inv.ravel()
    Vw = V[first]
    T = inv[T]
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & \
        (T[:, 0] != T[:, 2])
    T = T[ok]
    a, b, c = Vw[T[:, 0]], Vw[T[:, 1]], Vw[T[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    good = ln > 1e-12
    n = n / np.maximum(ln, 1e-12)[:, None]
    # roof: faces that look upwards (walls are vertical,
    # floors look down)
    roof = good & (n[:, 2] > 0.17)
    T, n = T[roof], n[roof]
    if T.shape[0] == 0:
        return np.zeros((0, 2, 2))
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    F = np.tile(np.arange(T.shape[0]), 3)
    E = np.sort(E, axis=1)
    u, ei, cnt = np.unique(E, axis=0, return_inverse=True,
                           return_counts=True)
    ei = ei.ravel()
    o = np.argsort(ei, kind="stable")
    ei_s, F_s = ei[o], F[o]
    start = np.r_[0, np.cumsum(cnt)[:-1]]
    draw = cnt != 2
    two = np.flatnonzero(cnt == 2)
    f1 = F_s[start[two]]
    f2 = F_s[start[two] + 1]
    cosang = np.sum(n[f1] * n[f2], axis=1)
    draw[two] = cosang < math.cos(math.radians(angle))
    seg = u[draw]
    P = np.stack([Vw[seg[:, 0], :2], Vw[seg[:, 1], :2]], axis=1)
    keep = np.hypot(*(P[:, 1] - P[:, 0]).T) > weld
    return P[keep]


def chain_segments(S, tol_):
    """Join segments with shared ends into polylines."""
    if S.shape[0] == 0:
        return []
    key = np.round(S.reshape(-1, 2) / tol_).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel().reshape(-1, 2)
    adj = {}
    for k, (p, q) in enumerate(inv.tolist()):
        adj.setdefault(p, []).append((k, q))
        adj.setdefault(q, []).append((k, p))
    pos = {}
    for k, (p, q) in enumerate(inv.tolist()):
        pos[p] = S[k, 0]
        pos[q] = S[k, 1]
    used = bytearray(S.shape[0])
    lines = []
    # start at ends and junctions first, then the loops
    order = sorted(adj, key=lambda v: len(adj[v]) == 2)
    for v0 in order:
        for k, w in adj[v0]:
            if used[k]:
                continue
            used[k] = 1
            line = [v0, w]
            cur = w
            while len(adj[cur]) == 2:
                nxt = [(k2, w2) for k2, w2 in adj[cur]
                       if not used[k2]]
                if not nxt:
                    break
                used[nxt[0][0]] = 1
                cur = nxt[0][1]
                line.append(cur)
            lines.append(np.array([pos[v] for v in line]))
    return lines


def building_meshes(lo, hi, ox, oy, s, log):
    """swissBUILDINGS3D meshes (model units), downloaded once
    per 1 km tile into the temp folder."""
    import zipfile
    parts = []
    e0, n0 = ox + lo[0] * s, oy + lo[1] * s
    e1, n1 = ox + hi[0] * s, oy + hi[1] * s
    tiles = stac_newest("ch.swisstopo.swissbuildings3d_2",
                        e0, n0, e1, n1)
    if len(tiles) > 25:
        raise ValueError(
            "{} tiles of swissBUILDINGS3D are too many to download "
            "and read (up to 25, about 5 x 5 km). Draw a smaller "
            "'area' for the roof plan".format(len(tiles)))
    for tile, (year, it) in sorted(tiles.items()):
        href = pick_asset(it, (".dxf.zip", ".dxf"))
        if href is None:
            continue
        path = cached_tile(href)
        dxfs = [path]
        if path.lower().endswith(".zip"):
            dxfs = []
            with zipfile.ZipFile(path) as z:
                for nm in z.namelist():
                    if not nm.lower().endswith(".dxf"):
                        continue
                    tgt = os.path.join(cache_dir(),
                                       os.path.basename(nm))
                    if not os.path.exists(tgt):
                        with z.open(nm) as a, open(tgt, "wb") as b:
                            b.write(a.read())
                    dxfs.append(tgt)
        for f in dxfs:
            for g in read_dxf(f):
                for m in to_meshes(g, False):
                    V, T = mesh_tris(m)
                    if T.shape[0] == 0:
                        continue
                    c = V[T].mean(axis=1)
                    inb = ((c[:, 0] > e0 - 30) & (c[:, 0] < e1 + 30)
                           & (c[:, 1] > n0 - 30)
                           & (c[:, 1] < n1 + 30))
                    if not inb.any():
                        continue
                    V = np.column_stack([(V[:, 0] - ox) / s,
                                         (V[:, 1] - oy) / s,
                                         V[:, 2] / s])
                    parts.append((V, T[inb]))
    log.append("roof lines from swissBUILDINGS3D, {} tile(s) "
               "(kept in the temp folder)".format(len(tiles)))
    return parts


def roof_lines(lo, hi, ox, oy, s, zfun, step, log):
    parts = building_meshes(lo, hi, ox, oy, s, log)
    if not parts:
        return []
    weld = 0.01 / s
    segs = [roof_edges(V, T, weld) for V, T in parts]
    S = np.concatenate([q for q in segs if q.shape[0]] or
                       [np.zeros((0, 2, 2))])
    out = []
    for P in chain_segments(S, weld):
        for run in clip_line(P, lo, hi):
            if run.shape[0] >= 2:
                out.append(to_curve(run, zfun, step))
    return out


# =================================================== contours

def plan_contours(mesh, lo, hi, ox, oy, s, cstep, drape, z_plan,
                  log):
    """Contour lines: from the terrain if there is one, else
    from swissALTI3D (2 m grid, downloaded once per tile)."""
    if mesh is not None:
        zg, x0, y0, cell = height_grid(mesh)
        log.append("contours from the terrain")
    else:
        zg, x0, y0, cell = alti_grid(lo, hi, ox, oy, s)
        zg = soften(zg, 1.0)
        log.append("contours from swissALTI3D ({:.0f} m grid)"
                   .format(cell * s))
    zmin, zmax = float(np.nanmin(zg)), float(np.nanmax(zg))
    if (zmax - zmin) / cstep > 1000:
        raise ValueError("'contour' {:g} gives too many lines"
                         .format(cstep))
    k = int(math.ceil(zmin / cstep - 1e-9))
    minor, major = [], []
    while k * cstep <= zmax + 1e-9:
        lv = k * cstep
        for p, closed in march(zg, lv, x0, y0, cell):
            p = smooth_line(p, 2, closed)
            if closed:
                p = np.vstack([p, p[:1]])
            for run in clip_line(p, lo, hi):
                if run.shape[0] < 2:
                    continue
                z = lv if drape else z_plan
                c = rg.PolylineCurve([rg.Point3d(x, y, z) for x, y
                                      in run.tolist()])
                (major if k % 5 == 0 else minor).append(c)
        k += 1
    return minor, major


def alti_grid(lo, hi, ox, oy, s):
    """swissALTI3D 2 m heights of the box, model units."""
    import zipfile
    e0, n0 = ox + lo[0] * s - 10, oy + lo[1] * s - 10
    e1, n1 = ox + hi[0] * s + 10, oy + hi[1] * s + 10
    tiles = stac_newest("ch.swisstopo.swissalti3d", e0, n0, e1, n1)
    # at most about 4 million heights: 2 m up to 4 x 4 km, then
    # 4, 6, 8 ... m (10 x 10 km: 6 m)
    step_m = 2.0
    while ((e1 - e0) / step_m) * ((n1 - n0) / step_m) > 4.0e6:
        step_m += 2.0
    arrs = []
    for tile, (year, it) in sorted(tiles.items()):
        href = pick_asset(it, ("_2_2056_5728.xyz.zip",))
        if href is None:
            continue
        path = cached_tile(href)
        with zipfile.ZipFile(path) as z:
            for nm in z.namelist():
                if not nm.lower().endswith(".xyz"):
                    continue
                txt = z.read(nm).decode("ascii", "replace")
                body = txt.split("\n", 1)[1]
                a = np.fromstring(body, sep=" ").reshape(-1, 3)
                if step_m > 2.0:
                    # coarser grid for large areas: keep every
                    # k-th point in both directions
                    kk = int(round(step_m / 2.0))
                    gi = np.rint((a[:, 0] - 1.0) / 2.0).astype(int)
                    gj = np.rint((a[:, 1] - 1.0) / 2.0).astype(int)
                    a = a[(gi % kk == 0) & (gj % kk == 0)]
                a = a[(a[:, 0] >= e0) & (a[:, 0] <= e1)
                      & (a[:, 1] >= n0) & (a[:, 1] <= n1)]
                arrs.append(a)
    if not arrs:
        raise ValueError("no swissALTI3D tiles found")
    A = np.vstack(arrs)
    gx0, gy0 = A[:, 0].min(), A[:, 1].min()
    i = np.rint((A[:, 0] - gx0) / step_m).astype(int)
    j = np.rint((A[:, 1] - gy0) / step_m).astype(int)
    zg = np.full((j.max() + 1, i.max() + 1), np.nan)
    zg[j, i] = A[:, 2]
    return (zg / s, (gx0 - ox) / s, (gy0 - oy) / s, step_m / s)


safe_run(main, "Site Plan", DESCRIPTIONS)
