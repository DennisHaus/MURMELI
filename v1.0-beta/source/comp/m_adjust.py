

DESCRIPTIONS = {
    "area": (
        "Closed curve(s) where the terrain may change (List\n"
        "Access; default: everywhere)."),
    "mode": (
        "0 = ponds: no standing water deeper than 'target'\n"
        "1 = flood: after the rain nowhere deeper than\n"
        "    'target' (each round runs a Flood simulation)\n"
        "2 = slopes: no slope steeper than 'target' degrees"),
    "target": (
        "Modes 0 and 1: deepest water allowed in m (default\n"
        "0.1). Mode 2: steepest slope allowed in degrees\n"
        "(default 30)."),
    "rain": "Rain in mm for mode 1 (default 50).",
    "hours": "Duration of the rain in hours for mode 1 (default 1).",
    "iterations": (
        "Rounds of testing and changing (default 6). Each\n"
        "round changes part of what fails, so the terrain\n"
        "settles gently."),
    "cell": (
        "Raster size in model units (0 = automatic; mode 1\n"
        "uses about 10'000 cells, each round is a Flood\n"
        "simulation)."),
    "refine": "Mesh edge length (0 = auto, -1 = off).",
    "result": "The adjusted terrain.",
    "states": (
        "The terrain after every round, coloured by the change\n"
        "(red cut, blue fill)."),
    "history": (
        "The tested value after every round: deepest water in\n"
        "m or steepest slope in degrees."),
    "film": "For Export Video: the terrain settling round by "
            "round.",
    "cut": "Earth cut in m3.",
    "fill": "Earth filled in m3.",
    "net": "Fill minus cut in m3.",
}
OUTPUT_NAMES = ["result", "states", "history", "film", "cut",
                "fill", "net", "info"]


def pond_depth(Z, cm):
    filled, _, _ = flow_routing(Z, cm)
    return np.asarray(filled).reshape(Z.shape) - Z


def flood_depth(Z, cm, rain_mm, hours):
    step = 300.0
    rain = design_storm(rain_mm, hours, step / 3600.0, 1)
    rain_i = [r / (step / 3600.0) for r in rain]
    t_end = (len(rain) * step / 3600.0 + 0.5) * 3600.0
    infil = np.full(Z.shape, 5.0)
    rough = np.full(Z.shape, 0.05)
    res = flood(Z, cm, rain_i, step, t_end, infil, rough, [])
    return res["hmax"]


def slide(Z, ok, allowed, tan_a, cm, sweeps=300):
    """Earth moves from too steep slopes to their foot, the
    volume stays the same."""
    # along the axes, so that also the diagonal stays below
    lim = tan_a * cm / math.sqrt(2.0)
    for _ in range(sweeps):
        moved = False
        for ax in (0, 1):
            d = np.diff(Z, axis=ax)
            if ax == 0:
                a_ok = allowed[1:, :] & allowed[:-1, :]
            else:
                a_ok = allowed[:, 1:] & allowed[:, :-1]
            ex = np.where(a_ok, np.abs(d) - lim, 0.0)
            ex = np.where(np.isfinite(ex), ex, 0.0)
            m = np.where(ex > 0, 0.25 * ex * np.sign(d), 0.0)
            if not (ex > 0).any():
                continue
            moved = True
            if ax == 0:
                Z[1:, :] -= m
                Z[:-1, :] += m
            else:
                Z[:, 1:] -= m
                Z[:, :-1] += m
        if not moved:
            break
    return Z


def max_slope_deg(Z, ok, allowed, cm):
    gy, gx = np.gradient(np.where(ok, Z, np.nanmean(Z)), cm)
    a = np.degrees(np.arctan(np.hypot(gx, gy)))
    m = ndimage.binary_erosion(allowed, iterations=2) & \
        ndimage.binary_erosion(ok, iterations=2)
    return float(a[m].max()) if m.any() else 0.0


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    mode = min(max(get_opt("mode", 0, int), 0), 2)
    w = water_setup(route=False,
                    max_cells=10000 if mode == 1 else 250000)
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    allowed, _ = area_mask(w)
    allowed &= ok
    cm = g.cell * s
    Z0 = np.where(ok, w["zz"], np.nan) * s
    Z = np.where(ok, Z0, np.nanmax(Z0) + 50.0)
    n_it = max(1, min(40, get_opt("iterations", 6, int)))
    if mode == 2:
        target = get_opt("target", 30.0, float)
        tan_a = math.tan(math.radians(min(max(target, 1.0), 85.0)))
    else:
        target = max(0.0, get_opt("target", 0.1, float))
    rain = max(0.0, get_opt("rain", 50.0, float))
    hours = max(0.1, get_opt("hours", 1.0, float))
    hist, zs = [], []

    def measure(Zc):
        if mode == 2:
            return max_slope_deg(np.where(ok, Zc, np.nan), ok,
                                 allowed, cm), None
        d = pond_depth(np.where(ok, Zc, np.nan), cm) if mode == 0 \
            else flood_depth(np.where(ok, Zc, np.nan), cm, rain,
                             hours)
        d = np.where(ok, np.nan_to_num(d), 0.0)
        return float(d[allowed].max()) if allowed.any() else 0.0, d
    for it in range(n_it):
        stage(it, n_it, "round {} of {}".format(it + 1, n_it))
        v, d = measure(Z)
        hist.append(round(v, 3))
        if v <= target + 1e-4:
            break
        if mode == 2:
            # coarse to fine: long slopes settle quickly
            for f in (8, 4, 2, 1):
                if min(Z.shape) // f < 8:
                    continue
                if f == 1:
                    Z = slide(Z, ok, allowed, tan_a, cm)
                    continue
                Zc = Z[::f, ::f].copy()
                ac = allowed[::f, ::f]
                Zn = slide(Zc.copy(), ok[::f, ::f], ac, tan_a,
                           cm * f, 150)
                zf_ = (Z.shape[0] / Zc.shape[0],
                       Z.shape[1] / Zc.shape[1])
                dzc = ndimage.zoom(Zn - Zc, zf_, order=1)
                dzc = dzc[:Z.shape[0], :Z.shape[1]]
                pad = np.zeros(Z.shape)
                pad[:dzc.shape[0], :dzc.shape[1]] = dzc
                Z = Z + np.where(allowed, pad, 0.0)
        else:
            ex = np.where(allowed, d - target, 0.0)
            ex = np.maximum(ex, 0.0)
            # raise the low spots by part of what is too deep,
            # softened, never above the water level
            up = ndimage.gaussian_filter(ex * 0.8, 0.8)
            up = np.minimum(up, np.maximum(d - target * 0.5, 0))
            Z = Z + np.where(allowed, up, 0.0)
        zs.append(Z.copy())
    else:
        v, _ = measure(Z)
        hist.append(round(v, 3))
    if not zs:
        zs = [Z.copy()]
    dzs = [np.where(ok, (zk - Z0) / s, 0.0) for zk in zs]
    top = max(float(max(np.abs(d).max() for d in dzs)), 1e-9)
    if hist and hist[0] <= target + 1e-4:
        remark("The terrain meets the target already: nothing "
               "to adjust.")
    res = run_operation(dz_op(g, dzs[-1]),
                        "Adjust: {}".format(["ponds", "flood",
                                             "slopes"][mode]),
                        lambda t: g.cell * 2)
    for key in ("result", "cut", "fill", "net"):
        out[key] = res.get(key)
    out["states"] = [terrain_with(w, d, d, PAL_CF, -top, top)
                     for d in dzs]
    out["history"] = hist
    out["film"] = grid_film(w, "adjust", "rounds",
                            list(range(len(dzs) + 1)),
                            [np.zeros(ok.shape)] + dzs, PAL_CF,
                            -top, top, top * 0.02)
    unit = "deg" if mode == 2 else "m"
    met = hist[-1] <= target + 1e-3
    summary("{} after {} rounds".format(
        "met" if met else "not met", len(dzs)))
    out["info"] = "\n".join([
        res.get("info", ""),
        "target {:g} {}: {} after {} round(s)".format(
            target, unit, "met" if met else "not yet met",
            len(dzs)),
        "history: " + ", ".join("{:g}".format(h) for h in hist),
    ])
    return out


safe_run(main, "Adjust", DESCRIPTIONS)
