

DESCRIPTIONS = {
    "source": (
        "Point where the material or water enters the space,\n"
        "e.g. the mouth of a torrent or an inlet."),
    "volume": (
        "Volume of every event in m3 (List Access): one value\n"
        "for all 'events', or one value per event (e.g. a\n"
        "series of debris flows of different size)."),
    "events": "Number of events when 'volume' is one value "
              "(default 5).",
    "slope": (
        "Fall of the filling surface away from the source, in\n"
        "% (default 0 = level, as water in a basin; sediment\n"
        "a few %, debris flows 5-15 %)."),
    "area": (
        "Closed curve(s): the space that may be filled\n"
        "(optional; default: the whole terrain). When the\n"
        "filling reaches its edge, the space is full."),
    "cell": (
        "Raster size in model units (0 = automatic, about 500\n"
        "cells on the longer side)."),
    "result": "The terrain after the last event.",
    "states": (
        "The terrain after every event, coloured by the depth\n"
        "of the filling: for Section, Space-Time Stack."),
    "outlines": "Edge of the filling after every event.",
    "levels": (
        "Height of the filling surface at the source after\n"
        "every event (model units)."),
    "filled": "Volume in the space after every event, in m3.",
    "capacity": (
        "Volume the space holds before it overflows (or the\n"
        "filling leaves the 'area'), in m3."),
    "full": (
        "Number of the event at which the space is full\n"
        "(None = it holds all events)."),
    "film": "For Export Video: the space filling up.",
    "field": (
        "Depth of the filling as a raster (for Hachures\n"
        "'field')."),
    "cut": "Always 0: the events only fill.",
    "fill": "Volume laid down, in m3.",
    "net": "Fill minus cut in m3.",
    "legend": "Legend of the depth colours.",
}
OUTPUT_NAMES = ["result", "states", "outlines", "levels", "filled",
                "capacity", "full", "film", "field", "cut", "fill",
                "net", "legend", "info"]


def filling(Z, D, allowed, src, slope, cm2):
    """Functions of the level H at the source (m): deposit and
    whether it reaches the edge of the allowed space."""
    edge = allowed & ~ndimage.binary_erosion(allowed,
                                             border_value=0)
    st = np.ones((3, 3), bool)

    def region(H):
        S = H - slope * D
        cand = allowed & (S > Z)
        if not cand[src]:
            return np.zeros(Z.shape)
        lab, _ = ndimage.label(cand, structure=st)
        m = lab == lab[src]
        return np.where(m, S - Z, 0.0)

    def vol(H):
        return float(region(H).sum()) * cm2

    def spills(H):
        return bool((region(H) > 0)[edge].any())
    return region, vol, spills


def bisect(fn, lo, hi, n=40):
    """Largest x in [lo, hi] with fn(x) False (fn monotone)."""
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if fn(mid):
            hi = mid
        else:
            lo = mid
    return lo


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup(route=False, max_cells=250000)
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    src_p = load_points("source")
    if not src_p:
        remark("Connect a 'source' point: where the material or "
               "water enters.")
        out["info"] = "Connect a source."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    j, i = g.index_of(src_p[0].X, src_p[0].Y)
    j = min(max(j, 0), g.ny - 1)
    i = min(max(i, 0), g.nx - 1)
    if not ok[j, i]:
        error("The source lies outside the terrain.")
        return out
    vols = []
    for v in get_list("volume"):
        try:
            vols.append(max(0.0, float(v)))
        except Exception:
            pass
    if not vols:
        vols = [1000.0]
    if len(vols) == 1:
        vols = vols * max(1, get_opt("events", 5, int))
    slope = max(0.0, get_opt("slope", 0.0, float)) / 100.0
    allowed, polys = area_mask(w)
    if polys and not allowed[j, i]:
        error("The source lies outside 'area'.")
        return out
    Z = np.where(ok, w["zz"], np.nan) * s
    cm = g.cell * s
    cm2 = cm * cm
    Y, X = np.mgrid[0:g.ny, 0:g.nx]
    D = np.hypot(X - i, Y - j) * cm
    Zf = np.where(ok, Z, np.nanmax(Z) + 1e6)
    region, vol, spills = filling(Zf, D, allowed, (j, i), slope,
                                  cm2)
    z0 = float(Z[j, i])
    span = float(np.nanmax(Z) - np.nanmin(Z)) + slope * \
        float(D[allowed].max() if allowed.any() else 0) + 1.0
    show_progress(0.1, "capacity")
    H_sp = bisect(spills, z0, z0 + span)
    cap = vol(H_sp)
    if cap <= 0:
        warn("Nothing stays at the source: the ground falls "
             "away from it faster than the filling surface "
             "('slope'). Shape a hollow, or lower 'slope'.")
    cum, levels, depths, full = 0.0, [], [], None
    filled = []
    for k, v in enumerate(vols):
        stage(k, len(vols), "event {} of {}".format(k + 1,
                                                     len(vols)))
        cum += v
        if cum >= cap:
            H = H_sp
            if full is None:
                full = k + 1
        else:
            H = bisect(lambda h: vol(h) >= cum, z0, H_sp)
        d = region(H)
        depths.append(d)
        levels.append(round(float(H) / s, 4))
        filled.append(round(float(d.sum()) * cm2, 1))
    top = max(float(max(dd.max() for dd in depths)), 1e-6)
    pal = PAL_WATER if slope <= 0 else PAL_SED
    sts, outl = [], []
    for d in depths:
        sts.append(terrain_with(w, d / s, d, pal, 0.0, top,
                                grey_below=0.005))
        F = ndimage.gaussian_filter((d > 0).astype(float), 0.7)
        F[~ok] = np.nan
        outl.append(smooth_curves(w, F, 0.5, rounds=2, min_len=4))
    res = run_operation(dz_op(g, depths[-1] / s),
                        "Space to Be Filled: {} events".format(
                            len(vols)))
    for key in ("result", "cut", "fill", "net"):
        out[key] = res.get(key)
    out["states"] = sts
    out["outlines"] = tree_of(outl)
    out["levels"] = levels
    out["filled"] = filled
    out["capacity"] = round(float(cap), 1)
    out["full"] = full
    out["film"] = grid_film(w, "space to be filled", "events",
                            list(range(len(vols) + 1)),
                            [np.zeros(Z.shape)] + depths, pal,
                            0.0, top, top * 0.01, alpha=0.9)
    out["field"] = field_publish({
        "name": "filling", "unit": "m", "x0": float(g.xs[0]),
        "y0": float(g.ys[0]), "cell": float(g.cell),
        "signed": False,
        "values": np.where(ok, depths[-1], np.nan).astype(
            np.float32),
        "z": np.where(ok, w["zz"], np.nan).astype(np.float32)})
    out["legend"] = legend_ramp(
        "depth of the filling", 0.0, top, "m", pal,
        ["level surface" if slope <= 0 else
         "surface falls {:g} % from the source".format(slope * 100)])
    summary("full at event {}".format(full) if full else
            "{:.0f} % full".format(100 * filled[-1] / max(cap, 1e-9)))
    out["info"] = "\n".join([
        "{} events, {:,.0f} m3 in all".format(len(vols), sum(vols)),
        "capacity {:,.0f} m3 (filling surface at the source up "
        "to {:.2f})".format(cap, H_sp / s),
        ("full at event {}: {:,.0f} m3 overflow".format(
            full, sum(vols) - cap) if full else
         "holds all events: {:.0f} % full".format(
             100 * filled[-1] / max(cap, 1e-9))),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ])
    return out


safe_run(main, "Space to Be Filled", DESCRIPTIONS)
