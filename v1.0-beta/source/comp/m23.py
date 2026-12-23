

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "select": (
        "Catchments to pick (List Access): points (set one\n"
        "with a Point param and click into the catchment) or\n"
        "numbers, 0 = the first point, 1 = the second ..."),
    "picked": "Outline(s) of the picked catchment(s).",
    "picked_mesh": "Terrain of the picked catchment(s) only.",
    "picked_area": "Area of the picked catchment(s) in m2.",
})
DESCRIPTIONS.update({
    "rivers": (
        "River curves (List Access, optional), e.g. 'rivers' of\n"
        "River Network: the water follows them, through\n"
        "culverts and bridges and across flat valley floors,\n"
        "where the terrain alone leads it astray. The terrain\n"
        "itself stays as it is. Drawn curves work too; one\n"
        "that runs uphill is turned round."),
    "pts": (
        "Points (List Access): for each point the whole area\n"
        "whose water flows through it (its catchment). Set a\n"
        "point on a stream or at a valley exit; it is moved\n"
        "to the strongest flow within 'snap'. Several points\n"
        "along a river give nested catchments. Empty = the\n"
        "catchment of the main outlet of the site."),
    "rain": "Rain in mm for the runoff (default 10).",
    "coeff": "Runoff coefficient 0-1 (default 1).",
    "snap": (
        "Search radius in model units: each point moves to\n"
        "the strongest flow within it, so it sits on the\n"
        "stream and not beside it. Default 5 cells (see\n"
        "'cell'), 0 = use the point as it is. Too large and\n"
        "it may jump into a neighbouring valley."),
    "outline": (
        "Outline of every catchment as a smooth curve on the\n"
        "terrain (tree, one branch per catchment)."),
    "area": "Area of every catchment in m2.",
    "runoff": "Runoff of every catchment for 'rain', in m3.",
    "outlet": "The snapped points (where each catchment drains).",
    "mesh": (
        "Your terrain coloured by catchment, the rest grey.\n"
        "Nested catchments: the smaller one on top."),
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
    cells = []
    if pts:
        snap = get_opt("snap", 5.0 * g.cell, float)
        for p in pts:
            c = snap_outlet(g, w["acc_d8"], p.X, p.Y,
                            max(0.0, snap))
            if c is None or not ok.ravel()[c]:
                warn("A point is outside the terrain.")
                continue
            cells.append(c)
    else:
        # no point: the place where most water leaves the site
        edge = (w["recv"] < 0) & ok.ravel()
        acc = np.where(edge, w["acc_d8"], -1.0)
        cells.append(int(np.argmax(acc)))
        remark("No point given: catchment of the main outlet. "
               "Set a point in 'pts' for your own.")
    for c in cells:
        m = upstream_mask(w["recv"], w["order"], c,
                          zz.size).reshape(zz.shape) & ok
        masks.append(m)
        j, i = divmod(c, g.nx)
        outlets.append(rg.Point3d(float(g.xs[i]),
                                  float(g.ys[j]),
                                  float(zz[j, i])))
    # nested catchments: the smaller ones are coloured on top
    labels = np.zeros(zz.shape, dtype=np.int64)
    for k in sorted(range(1, len(masks) + 1),
                    key=lambda k: masks[k - 1].sum()):
        labels[masks[k - 1] & (labels == 0)] = k
    outl, area = [], []
    for k in range(1, len(masks) + 1):
        m = masks[k - 1]
        area.append(round(float(m.sum() * w["cell_m2"]), 2))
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
        "{} catchment(s) upstream of {}, site {:,.1f} m2".format(
            len(masks), "your point(s)" if pts else
            "the main outlet", site),
        "areas: " + ", ".join("{:,.0f} m2".format(a)
                              for a in area),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ] + river_note(w))
    return out


safe_run(main, "Watershed", DESCRIPTIONS)
