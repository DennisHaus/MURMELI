

DESCRIPTIONS = {
    "area": (
        "Closed curve(s) where the terraces are shaped\n"
        "(List Access). Outside, the terrain stays as it is."),
    "levels": (
        "Water level of every terrace as an absolute height in\n"
        "model units (List Access), e.g. the water surface of\n"
        "a yearly flood, a 30-year and a 100-year flood.\n"
        "Default: every 'step' from the lowest point up."),
    "periods": (
        "Return period of every level in years, e.g. 1, 30,\n"
        "100 (List Access; labels only)."),
    "step": (
        "Height between the terraces in m when no 'levels'\n"
        "are given (default 0.5)."),
    "sa": (
        "Slope of the risers between the terraces in degrees\n"
        "(default 26, about 1:2)."),
    "refine": "Mesh edge length (0 = auto, -1 = off).",
    "result": "The terraced terrain.",
    "shorelines": (
        "Water line of every level on the new terrain (one\n"
        "branch per level), flat at the level."),
    "areas": (
        "Area flooded at every level inside 'area', in m2."),
    "labels": "Level, return period and flooded area as text.",
    "cut": "Earth cut in m3.",
    "fill": "Earth filled in m3.",
    "net": "Fill minus cut in m3.",
}
OUTPUT_NAMES = ["result", "shorelines", "areas", "labels", "cut",
                "fill", "net", "info"]


def terraces(z, inside, levels, drop):
    """Floor every cell inside to the level below it, then
    shape risers no steeper than 'drop' per cell."""
    zq = z.copy()
    k = np.searchsorted(levels, z, "right") - 1
    flat = inside & (k >= 0)
    zq[flat] = levels[np.clip(k[flat], 0, len(levels) - 1)]
    out = zq.copy()
    zf = np.where(np.isnan(z), np.nanmean(z), z)
    out = np.where(np.isnan(out), zf, out)
    fixed = ~inside
    for it in range(400):
        # risers: the foot of every step is filled up
        mx = ndimage.maximum_filter(out, 3) - drop
        new = np.where(inside, np.maximum(out, mx), out)
        new[fixed] = out[fixed]
        if np.abs(new - out).max() < drop * 1e-3:
            out = new
            break
        out = new
    return out


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup(route=False, max_cells=400000)
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, s = w["g"], w["ok"], w["s"]
    inside, polys = area_mask(w)
    if not polys:
        remark("Connect a closed curve to 'area': where the "
               "terraces go.")
        out["info"] = "Connect an area."
        return out
    if not inside.any():
        error("'area' does not lie on the terrain.")
        return out
    zz = w["zz"]
    lv = []
    for v in get_list("levels"):
        try:
            lv.append(float(v))
        except Exception:
            pass
    if not lv:
        step = max(0.01, get_opt("step", 0.5, float)) / s
        z0 = math.floor(float(zz[inside].min()) / step) * step
        lv = list(np.arange(z0, float(zz[inside].max()), step))
    lv = sorted(lv)
    per = [str(p) for p in get_list("periods")]
    sa = min(80.0, max(5.0, get_opt("sa", 26.0, float)))
    drop = math.tan(math.radians(sa)) * g.cell
    show_progress(0.3, "terraces")
    zn = terraces(zz, inside, np.asarray(lv), drop)
    dz = np.where(ok, zn - zz, 0.0)
    res = run_operation(dz_op(g, dz), "Flood Levels: {} levels, "
                        "risers {:g} deg".format(len(lv), sa),
                        lambda t: g.cell * 3, [
                            (float(P[:, 0].min()) - g.cell * 3,
                             float(P[:, 1].min()) - g.cell * 3,
                             float(P[:, 0].max()) + g.cell * 3,
                             float(P[:, 1].max()) + g.cell * 3)
                            for P in polys])
    for key in ("result", "cut", "fill", "net"):
        out[key] = res.get(key)
    shores, areas, labels = [], [], []
    a2 = (g.cell * s) ** 2
    wn = dict(w, zz=zn)
    for k, L in enumerate(lv):
        F = np.where(ok, (L + 1e-6) - zn, np.nan)
        shores.append(flat_curves(wn, F, 0.0, L))
        ar = float((inside & (zn <= L + 1e-6)).sum()) * a2
        areas.append(round(ar, 1))
        p = per[k] if k < len(per) else ""
        labels.append("{}{:.2f}: {:,.0f} m2 flooded".format(
            ("return period {}: ".format(p) if p else ""), L, ar))
    out["shorelines"] = tree_of(shores)
    out["areas"] = areas
    out["labels"] = labels
    out["info"] = res.get("info", "") + "\n" + "\n".join(labels)
    summary("{} terraces".format(len(lv)))
    return out


safe_run(main, "Flood Levels", DESCRIPTIONS)
