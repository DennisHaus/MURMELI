

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "select": (
        "Catchments to pick (List Access): points (set one\n"
        "with a Point param and click into the catchment) or\n"
        "numbers, 0 = the largest, 1 = the next ..."),
    "picked": "Outline(s) of the picked catchment(s).",
    "picked_mesh": "Terrain of the picked catchment(s) only.",
    "picked_area": "Area of the picked catchment(s) in m2.",
})
DESCRIPTIONS.update({
    "pts": (
        "Outlet points (List Access). Empty = all catchments\n"
        "of the site. With points: the area upstream of\n"
        "each point (snapped to the strongest flow nearby)."),
    "min_area": (
        "Smallest catchment that is shown, in m2\n"
        "(0 = automatic, 1 % of the site)."),
    "rain": "Rain in mm for the runoff (default 10).",
    "coeff": "Runoff coefficient 0-1 (default 1).",
    "snap": (
        "Search radius in model units to snap outlet points\n"
        "onto the flow path (default 2 cells, 0 = off)."),
    "outline": (
        "Outline of every catchment as a smooth curve on the\n"
        "terrain (tree, one branch per catchment)."),
    "area": "Area of every catchment in m2.",
    "runoff": "Runoff of every catchment for 'rain', in m3.",
    "outlet": (
        "Where every catchment drains: the lowest point of\n"
        "its depression, its exit at the edge, or the\n"
        "snapped outlet point."),
    "mesh": (
        "Your terrain coloured by catchment; areas smaller\n"
        "than min_area stay grey."),
})
OUTPUT_NAMES = ["outline", "area", "runoff", "outlet", "mesh",
                "picked", "picked_mesh", "picked_area",
                "info"]


def upstream_mask(recv, order, outlet, n):
    rl = recv.tolist()
    up = bytearray(n)
    up[outlet] = 1
    for c in order:
        r = rl[c]
        if r >= 0 and up[r]:
            up[c] = 1
    return np.frombuffer(bytes(up), dtype=np.uint8).astype(bool)


def smooth_labels(lab, n):
    """Remove one-cell fingers: every cell takes the label that
    is strongest in its neighbourhood."""
    if n == 0:
        return lab
    best = np.zeros(lab.shape)
    out = np.zeros_like(lab)
    for k in range(1, n + 1):
        f = ndimage.gaussian_filter((lab == k).astype(float), 1.5)
        take = f > best
        best = np.where(take, f, best)
        out = np.where(take, k, out)
    out[lab == 0] = 0
    return out


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, zz, ok = w["g"], w["zz"], w["ok"]
    rain = max(0.0, get_opt("rain", 10.0, float))
    coeff = min(1.0, max(0.0, get_opt("coeff", 1.0, float)))
    site = ok.sum() * w["cell_m2"]
    masks, outlets = [], []
    pts = load_points("pts")
    if pts:
        snap = get_opt("snap", 2.0 * g.cell, float)
        for p in pts:
            c = snap_outlet(g, w["acc_d8"], p.X, p.Y,
                            max(0.0, snap))
            if c is None or not ok.ravel()[c]:
                warn("An outlet point is outside the terrain.")
                continue
            m = upstream_mask(w["recv"], w["order"], c,
                              zz.size).reshape(zz.shape) & ok
            masks.append(m)
            j, i = divmod(c, g.nx)
            outlets.append(rg.Point3d(float(g.xs[i]),
                                      float(g.ys[j]),
                                      float(zz[j, i])))
    else:
        nb = len(w["basins"])
        lab = catchment_labels(w["recv"], w["order"],
                               w["basin_lab"], nb).reshape(zz.shape)
        lab[~ok] = 0
        labs, counts = np.unique(lab[ok], return_counts=True)
        thr = get_opt("min_area", 0.0, float)
        if thr <= 0:
            thr = site * 0.01
        keep = [(l, c) for l, c in zip(labs.tolist(),
                                       counts.tolist())
                if c * w["cell_m2"] >= thr]
        keep.sort(key=lambda lc: -lc[1])
        for l, _ in keep:
            masks.append(lab == l)
            if l <= nb:
                b = w["basins"][l - 1]["mask"]
                k = np.argmin(np.where(b, zz, np.inf))
            else:
                k = l - nb - 1
            j, i = divmod(int(k), g.nx)
            outlets.append(rg.Point3d(float(g.xs[i]),
                                      float(g.ys[j]),
                                      float(zz[j, i])))
    labels = np.zeros(zz.shape, dtype=np.int64)
    for k, m in enumerate(masks, 1):
        labels[m & (labels == 0)] = k
    if not pts:
        labels = smooth_labels(labels, len(masks))
    outl, area = [], []
    for k in range(1, len(masks) + 1):
        m = labels == k if not pts else masks[k - 1]
        area.append(round(float(m.sum()) * w["cell_m2"], 2))
        f = ndimage.gaussian_filter(m.astype(float), 1.2)
        f[~ok] = np.nan
        crvs = smooth_curves(w, f, 0.5, rounds=3, min_len=8)
        # keep the main outline and real islands only
        crvs.sort(key=lambda c: -c.GetLength())
        outl.append(crvs[:1] + [c for c in crvs[1:]
                                if c.GetLength() > 8 * g.cell])
    out["outline"] = tree_of(outl)
    out["area"] = area
    out["runoff"] = [round(a * rain / 1000.0 * coeff, 3)
                     for a in area]
    out["outlet"] = outlets
    rgbs = label_colors(labels)
    flat_rgb = rgbs.reshape(-1, 3)
    # colours by nearest raster cell (labels must not blend)
    if "disp" not in w:
        w["disp"] = display_mesh(w)
    V, T = w["disp"]
    r, c = g.rc(V[:, :2])
    ri = np.clip(np.rint(r).astype(int), 0, g.ny - 1)
    ci = np.clip(np.rint(c).astype(int), 0, g.nx - 1)
    vcol = flat_rgb[ri * g.nx + ci]
    vlab = labels.ravel()[ri * g.nx + ci]
    picks = []
    for item in get_list("select"):
        k = None
        try:
            if isinstance(item, (int, float)) or str(item).strip() \
                    .lstrip("-").isdigit():
                k = int(float(str(item))) + 1
        except Exception:
            k = None
        if k is None:
            p = to_point(item)
            if p is not None:
                r_, c_ = g.rc(np.array([[p.X, p.Y]]))
                jj = int(np.clip(np.rint(r_[0]), 0, g.ny - 1))
                ii = int(np.clip(np.rint(c_[0]), 0, g.nx - 1))
                k = int(labels[jj, ii])
        if k is None or k < 1 or k > len(masks):
            warn("'select' {} is not a catchment.".format(item))
            continue
        if k not in picks:
            picks.append(k)
    if picks:
        on = np.isin(vlab, picks)
        grey = vcol.mean(axis=1, keepdims=True) * 0.25 + 175
        vcol = np.where(on[:, None], vcol, grey).astype(np.uint8)
        fsel = on[T].all(axis=1)
        out["picked"] = [c for k in picks for c in outl[k - 1]]
        out["picked_area"] = [area[k - 1] for k in picks]
        if fsel.any():
            used = np.unique(T[fsel])
            remap = np.full(V.shape[0], -1)
            remap[used] = np.arange(used.size)
            Ts = remap[T[fsel]]
            out["picked_mesh"] = build_mesh_rgb(
                V[used], np.column_stack([Ts, Ts[:, 2]]),
                vcol[used])
    out["mesh"] = build_mesh_rgb(V, np.column_stack([T, T[:, 2]]),
                                 vcol)
    out["info"] = "\n".join([
        "{} catchment(s){}, total {:,.1f} m2 of {:,.1f} m2"
        .format(len(masks), " upstream of points" if pts else "",
                sum(area), site),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ])
    return out


safe_run(main, "Watershed", DESCRIPTIONS)
