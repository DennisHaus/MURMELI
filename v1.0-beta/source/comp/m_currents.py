

DESCRIPTIONS = {
    "field": (
        "The 'field' output of Flood: water depth and flow\n"
        "over time. For a river: Flood with an 'inflow' curve\n"
        "and a 'discharge'."),
    "show": (
        "Moment to draw, in hours from the start of the Flood\n"
        "run (default -1 = the moment with the most water\n"
        "moving)."),
    "spacing": (
        "Distance between neighbouring lines in model units\n"
        "(default: about 1/8 of the river width). Smaller\n"
        "= more, denser lines; larger = a calmer drawing."),
    "min_depth": (
        "Water shallower than this, in m, is left out\n"
        "(default 0.03): the lines stay in the river and do\n"
        "not run over wet meadows."),
    "arrows": (
        "Spacing of arrows that show direction and speed, in\n"
        "model units (default 0 = none)."),
    "lines": (
        "Streamlines on the water surface, evenly spaced;\n"
        "they never touch."),
    "speeds": "Mean speed along every line in m/s.",
    "arrows_out": "Arrows along the flow, longer where faster.",
    "mesh": "Water surface coloured by speed.",
    "film": (
        "For Export Video: the lines as moving dashes, fast\n"
        "lines thicker."),
    "legend": "Legend of the speed colours.",
}
OUTPUT_NAMES = ["lines", "speeds", "arrows_out", "mesh", "film",
                "legend", "info"]
PAL_FLOW = [(0.0, (196, 210, 222)), (0.35, (110, 150, 190)),
            (0.7, (44, 80, 126)), (1.0, (18, 26, 58))]


class _G(object):
    def __init__(self, F, ny, nx):
        self.xs = F["x0"] + np.arange(nx) * F["cell"]
        self.ys = F["y0"] + np.arange(ny) * F["cell"]
        self.cell = F["cell"]


def pick_frame(F):
    show = get_opt("show", -1.0, float)
    ts = F["times"]
    if show >= 0:
        return int(np.argmin(np.abs(np.asarray(ts) - show)))
    q = [float((h * np.hypot(vx, vy)).sum())
         for h, vx, vy in zip(F["h"], F["vx"], F["vy"])]
    return int(np.argmax(q))


def integrate(seeds, vx, vy, wet, cell, n_steps, sign):
    """All seeds at once, RK2, steps of half a cell along the
    flow (sign -1: upstream). -> (n_steps + 1, n, 2) in
    row/col, NaN after a line stops."""
    ny, nx = wet.shape
    P = seeds.astype(float).copy()
    out = np.full((n_steps + 1, P.shape[0], 2), np.nan)
    out[0] = P
    alive = np.ones(P.shape[0], bool)
    st = 0.5

    def vel(Q):
        r, c = Q[:, 0], Q[:, 1]
        u = ndimage.map_coordinates(vx, [r, c], order=1,
                                    mode="nearest")
        v = ndimage.map_coordinates(vy, [r, c], order=1,
                                    mode="nearest")
        w = ndimage.map_coordinates(wet, [r, c], order=1,
                                    mode="constant", cval=0.0)
        n = np.hypot(u, v)
        good = (w > 0.5) & (n > 1e-4) & (r >= 0) & (c >= 0) & \
            (r <= ny - 1) & (c <= nx - 1)
        n = np.maximum(n, 1e-9)
        # rows grow with y: d(row) = vy, d(col) = vx
        return np.column_stack([v / n, u / n]) * sign, good
    for k in range(n_steps):
        if not alive.any():
            break
        d1, g1 = vel(P)
        mid = P + d1 * st / 2.0
        d2, g2 = vel(mid)
        P = P + d2 * st
        alive &= g1 & g2
        out[k + 1][alive] = P[alive]
    return out


def streamlines(vx, vy, wet, sep_c):
    """Evenly spaced streamlines (in row/col units): many
    candidates traced at once, then kept greedily where they
    keep 'sep_c' cells from the lines already drawn."""
    ny, nx = wet.shape
    rr = np.arange(sep_c / 2.0, ny - 1, sep_c * 0.7)
    cc = np.arange(sep_c / 2.0, nx - 1, sep_c * 0.7)
    R, C = np.meshgrid(rr, cc, indexing="ij")
    seeds = np.column_stack([R.ravel(), C.ravel()])
    rng = np.random.default_rng(5)
    seeds += rng.uniform(-0.2, 0.2, seeds.shape) * sep_c
    w = ndimage.map_coordinates(wet, [seeds[:, 0], seeds[:, 1]],
                                order=0, mode="nearest")
    seeds = seeds[w > 0.5]
    if seeds.shape[0] == 0:
        return []
    if seeds.shape[0] > 4000:
        seeds = seeds[rng.choice(seeds.shape[0], 4000, False)]
    n_steps = int(min(3000, 2.5 * (nx + ny)))
    fw = integrate(seeds, vx, vy, wet, 1.0, n_steps, 1.0)
    bw = integrate(seeds, vx, vy, wet, 1.0, n_steps, -1.0)
    cand = []
    for k in range(seeds.shape[0]):
        a = bw[:, k]
        a = a[~np.isnan(a[:, 0])][::-1]
        b = fw[:, k]
        b = b[~np.isnan(b[:, 0])][1:]
        L = np.vstack([a, b])
        if L.shape[0] >= 4:
            cand.append(L)
    cand.sort(key=lambda L: -L.shape[0])
    # occupancy raster at half the spacing
    oc = max(sep_c / 3.0, 0.34)
    oy, ox = int(ny / oc) + 3, int(nx / oc) + 3
    occ = np.zeros((oy, ox), bool)
    keep = []
    min_pts = int(3 * sep_c / 0.5)
    for L in cand:
        i = np.clip((L[:, 0] / oc).astype(int) + 1, 0, oy - 1)
        j = np.clip((L[:, 1] / oc).astype(int) + 1, 0, ox - 1)
        near = np.zeros(L.shape[0], bool)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                near |= occ[np.clip(i + di, 0, oy - 1),
                            np.clip(j + dj, 0, ox - 1)]
        free = ~near
        if not free.any():
            continue
        # longest free stretch
        best, cur, b0, c0 = 0, 0, 0, 0
        for q, v in enumerate(free.tolist()):
            if v:
                if cur == 0:
                    c0 = q
                cur += 1
                if cur > best:
                    best, b0 = cur, c0
            else:
                cur = 0
        if best < min_pts:
            continue
        seg = L[b0:b0 + best]
        keep.append(seg)
        occ[np.clip((seg[:, 0] / oc).astype(int) + 1, 0, oy - 1),
            np.clip((seg[:, 1] / oc).astype(int) + 1, 0, ox - 1)] \
            = True
    return keep


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    fs = [f for f in field_load(get_list("field"))
          if f.get("kind") == "flow"]
    if not fs:
        remark("Connect the 'field' output of Flood (for a river:"
               " Flood with 'inflow' and 'discharge').")
        out["info"] = "Connect a Flood field."
        return out
    F = fs[0]
    k = pick_frame(F)
    h = np.asarray(F["h"][k], float)
    vx = np.asarray(F["vx"][k], float)
    vy = np.asarray(F["vy"][k], float)
    z = np.asarray(F["z"], float)
    s = F.get("s", 1.0)
    ny, nx = h.shape
    g = _G(F, ny, nx)
    md = max(0.0, get_opt("min_depth", 0.03, float))
    wet = ((h > md) & ~np.isnan(z)).astype(float)
    if wet.sum() < 4:
        warn("No water deeper than 'min_depth' at {:.2f} h."
             .format(F["times"][k]))
        out["info"] = "No water."
        return out
    rows, cols = np.nonzero(wet > 0.5)
    width = max(np.ptp(rows), np.ptp(cols), 1) * g.cell
    # river width ~ wet area / its length
    wid = float(wet.sum()) * g.cell / max(np.ptp(rows),
                                         np.ptp(cols), 1)
    sp = get_opt("spacing", 0.0, float)
    if sp <= 0:
        sp = max(min(wid / 8.0, width / 30.0), g.cell * 0.8)
    sep_c = max(sp / g.cell, 0.6)
    show_progress(0.2, "tracing the currents")
    lines = streamlines(vx, vy, wet, sep_c)
    if not lines:
        warn("No lines: the water hardly moves at this moment.")
        out["info"] = "No lines."
        return out
    speed = np.hypot(vx, vy)
    surf = np.where(np.isnan(z), 0.0, z) + h / s
    lift = width * 0.002
    vtop = max(float(np.percentile(speed[wet > 0.5], 98)), 1e-3)
    crvs, spd, pts3 = [], [], []
    for L in lines:
        L = L[::2] if L.shape[0] > 8 else L
        r, c = L[:, 0], L[:, 1]
        zz = ndimage.map_coordinates(surf, [r, c], order=1,
                                     mode="nearest") + lift
        sv = ndimage.map_coordinates(speed, [r, c], order=1,
                                     mode="nearest")
        x = g.xs[0] + c * g.cell
        y = g.ys[0] + r * g.cell
        P = np.column_stack([x, y, zz])
        pts3.append(P)
        crvs.append(rg.PolylineCurve([rg.Point3d(*p)
                                      for p in P.tolist()]))
        spd.append(round(float(sv.mean()), 3))
    out["lines"] = crvs
    out["speeds"] = spd
    rgb = ramp(np.clip(speed / vtop, 0, 1), PAL_FLOW)
    rgb[wet < 0.5] = GRAY
    zs = np.where(wet > 0.5, surf, np.nan)
    out["mesh"] = grid_mesh(g, zs, rgb.astype(float), lift * 0.3)
    asp = get_opt("arrows", 0.0, float)
    if asp > 0:
        with np.errstate(invalid="ignore", divide="ignore"):
            n = np.maximum(speed, 1e-9)
            ux, uy = vx / n, vy / n
        mag = np.where(wet > 0.5, np.clip(speed / vtop, 0, 1),
                       np.nan)
        arr, _ = arrow_field(g.xs, g.ys, zs, ux, uy, mag, asp,
                             lift=lift * 2, min_mag=0.05)
        out["arrows_out"] = arr
    # film: three classes of speed, faster = thicker and darker
    q = np.asarray(spd) / vtop
    lay = []
    for lo_, hi_, wd, col in ((0, 0.33, 0.0016, (110, 150, 190)),
                              (0.33, 0.66, 0.0028, (44, 80, 126)),
                              (0.66, 9e9, 0.0042, (18, 26, 58))):
        sel = [P for P, v in zip(pts3, q) if lo_ <= v < hi_]
        if not sel:
            continue
        lay.append({"type": "lines", "pts": sel,
                    "tv": [np.zeros(P.shape[0]) for P in sel],
                    "style": "flow", "rgb": col,
                    "width": width * wd, "period": sp * 1.6,
                    "speed": sp * 1.6 * (1.0 + 2.0 * lo_)})
    out["film"] = film_publish({
        "name": "currents", "unit": "", "t0": 0.0, "t1": 1.0,
        "layers": lay,
        "ground": {"x0": F["x0"], "y0": F["y0"], "cell": F["cell"],
                   "z": np.asarray(F["z"], np.float32)}})
    out["legend"] = legend_ramp("speed of the water", 0.0, vtop,
                                "m/s", PAL_FLOW,
                                ["grey = dry or shallower than "
                                 "{:g} m".format(md)])
    summary("{} lines".format(len(crvs)))
    out["info"] = "\n".join([
        "{} streamlines at {:.2f} h, spacing {:.3g}".format(
            len(crvs), F["times"][k], sp),
        "speed up to {:.2f} m/s (98 %: {:.2f})".format(
            float(speed[wet > 0.5].max()), vtop),
    ])
    return out


safe_run(main, "Currents", DESCRIPTIONS)
