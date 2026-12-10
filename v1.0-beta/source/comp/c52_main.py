

from scipy.spatial import cKDTree

DESCRIPTIONS = dict(TILE_DESCRIPTIONS)
DESCRIPTIONS.update({
    "pts": (
        "Stamp positions (List Access). If empty, the stamps\n"
        "are spread over 'crv' with distance 'dist'."),
    "crv": (
        "Closed outline(s) for automatic spreading\n"
        "(List Access)."),
    "dist": (
        "Distance between stamp centres in model units\n"
        "(default: the larger side of the scaled sample)."),
    "layout": (
        "Spreading pattern:\n"
        "0 = grid   1 = hex (default)   2 = random with\n"
        "    minimum distance 'dist'"),
    "vary_rot": (
        "Random extra rotation per stamp, +/- degrees\n"
        "(default 0)."),
    "vary_s": (
        "Random size variation per stamp, 0-1\n"
        "(0.3 = +/- 30 %, default 0)."),
    "edge": (
        "Soft edge of each stamp as share of its size,\n"
        "0-0.5 (default 0.15). 0 = hard edge."),
    "combine": (
        "Where stamps overlap:\n"
        "0 = add up (default)\n"
        "1 = keep the highest   2 = keep the lowest"),
    "seed": "Random seed: another number gives other variations.",
    "centers": "Stamp centres used (points on the terrain).",
})
OUTPUT_NAMES = ["result", "cut", "fill", "net", "centers",
                "info"]


def spread(crvs, dist, layout, seed, step):
    """Points inside the outlines with distance 'dist'."""
    rng = np.random.RandomState(seed)
    out = []
    for c in crvs:
        poly = curve_polyline(c, step)
        lo, hi = poly[:, :2].min(0), poly[:, :2].max(0)
        if layout == 2:
            n = int((hi[0] - lo[0]) * (hi[1] - lo[1])
                    / (dist * dist) * 6) + 10
            cand = lo + rng.rand(min(n, 200000), 2) * (hi - lo)
            cand = cand[in_poly(cand, poly)]
            keep = []
            grid = {}
            for p in cand.tolist():
                k = (int(p[0] // dist), int(p[1] // dist))
                ok = True
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        for q in grid.get((k[0] + a, k[1] + b), ()):
                            if (p[0] - q[0]) ** 2 + \
                                    (p[1] - q[1]) ** 2 < dist ** 2:
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        break
                if ok:
                    grid.setdefault(k, []).append(p)
                    keep.append(p)
            pts = np.array(keep).reshape(-1, 2)
        else:
            dy = dist * (math.sqrt(3) / 2 if layout == 1 else 1)
            ys = np.arange(lo[1] + dy / 2, hi[1], dy)
            rows = []
            for k, y in enumerate(ys):
                off = dist / 2 if (layout == 1 and k % 2) else 0
                xs = np.arange(lo[0] + dist / 2 + off, hi[0], dist)
                rows.append(np.column_stack(
                    [xs, np.full(xs.shape, y)]))
            pts = np.vstack(rows) if rows else np.zeros((0, 2))
            if pts.shape[0]:
                pts = pts[in_poly(pts, poly)]
        out.append(pts)
    return np.vstack(out) if out else np.zeros((0, 2))


def main():
    sx, sy, sz, ang, mirror, base = tile_params()
    layout = get_opt("layout", 1, int)
    vrot = math.radians(abs(get_opt("vary_rot", 0.0, float)))
    vs = min(0.95, abs(get_opt("vary_s", 0.0, float)))
    edge = min(0.5, max(0.0, get_opt("edge", 0.15, float)))
    comb = get_opt("combine", 0, int)
    seed = get_opt("seed", 1, int)
    tile = load_tile(mirror, base)
    if tile is None:
        return no_change("Stamp: no sample")
    if sx < 0:
        tile.h = tile.h[:, ::-1]
    if sy < 0:
        tile.h = tile.h[::-1, :]
    tw, td = tile.w * abs(sx), tile.d * abs(sy)
    dist = get_opt("dist", 0.0, float)
    if dist <= 0:
        dist = max(tw, td)
    pts = load_points("pts")
    if pts:
        cen = np.array([[p.X, p.Y] for p in pts])
    else:
        crvs = [c for c in load_curves("crv") if c.IsClosed]
        if not crvs:
            remark("Connect stamp points to 'pts' or an outline "
                   "to 'crv'.")
            return no_change("Stamp: no positions")
        cen = spread(crvs, dist, layout, seed,
                     max(dist / 8.0, 1e-3))
    rng = np.random.RandomState(seed + 7)
    n = cen.shape[0]
    rots = ang + (rng.uniform(-vrot, vrot, n) if vrot > 0
                  else np.zeros(n))
    follow = get_opt("slope", False, bool)
    state = {"rots": rots}
    scl = 1.0 + (rng.uniform(-vs, vs, n) if vs > 0
                 else np.zeros(n))
    rad = 0.5 * math.hypot(tw, td) * (1.0 + vs)
    def op(xyz):
        xy = xyz[:, :2]
        if follow and "aspect" not in state:
            fr = slope_frame(max(tw, td))
            # tile x-axis points downhill
            state["aspect"] = fr.aspect(cen)
            state["rots"] = rots + state["aspect"]
        rk = state["rots"]
        tree = cKDTree(xy)
        hits = tree.query_ball_point(cen, rad) if n else []
        if comb == 0:
            acc = np.zeros(xyz.shape[0])
        else:
            acc = np.full(xyz.shape[0], np.nan)
        for k in range(n):
            idx = np.asarray(hits[k], dtype=np.int64)
            if idx.size == 0:
                continue
            c, s_ = math.cos(rk[k]), math.sin(rk[k])
            dx = xy[idx, 0] - cen[k, 0]
            dy = xy[idx, 1] - cen[k, 1]
            u = (dx * c + dy * s_) / (tw * scl[k]) + 0.5
            v = (-dx * s_ + dy * c) / (td * scl[k]) + 0.5
            ins = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
            if not ins.any():
                continue
            idx, u, v = idx[ins], u[ins], v[ins]
            h = sz * scl[k] * tile.at(u, v)
            if edge > 0:
                d = np.minimum(np.minimum(u, 1 - u),
                               np.minimum(v, 1 - v))
                h = h * smoothstep(d / edge)
            if comb == 0:
                acc[idx] += h
            elif comb == 1:
                acc[idx] = np.fmax(acc[idx], h)
            else:
                acc[idx] = np.fmin(acc[idx], h)
        dz = np.nan_to_num(acc)
        return xyz[:, 2] + dz
    regions = [(x - rad, y - rad, x + rad, y + rad)
               for x, y in cen.tolist()]
    out = run_operation(op, "Stamp: {} stamps, distance {:.2f}, "
                        "tile {:.2f} x {:.2f}{}".format(
                            n, dist, tw, td,
                            ", facing downhill" if follow else ""),
                        min(tw, td) / 20.0, regions)
    base_xyz = globals().get("BASE_XYZ")
    cpts = []
    if base_xyz is not None and n:
        tr = cKDTree(base_xyz[:, :2])
        _, nn = tr.query(cen)
        for (x, y), i in zip(cen.tolist(), nn.tolist()):
            cpts.append(rg.Point3d(x, y, float(base_xyz[i, 2])))
    out["centers"] = cpts
    return out


safe_run(main, "Stamp", DESCRIPTIONS)
