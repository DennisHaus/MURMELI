

DESCRIPTIONS = {
    "field": (
        "Change in height as a raster for Hachures 'field':\n"
        "hachures where soil is carried away, dots where it\n"
        "is laid down."),
    "arrows": (
        "Spacing of the transport arrows in model units\n"
        "(0 = automatic, about 30 across; -1 = off)."),
    "film": (
        "For Export Video: the change over the years, worn\n"
        "ground in vermilion, deposits in indigo."),
    "arrows_out": (
        "Arrow field of the soil transport on the result:\n"
        "direction of the running water, longer where it\n"
        "carries more soil (shaft and head per arrow)."),
    "years": "Simulated years (default 100).",
    "k": (
        "Transport coefficient (default 0.0001). It gives\n"
        "losses of about 0.1-1 mm per year on fields; 10 x\n"
        "for bare soil, 0.1 x under grass."),
    "creep": (
        "Soil creep in m2 per year (default 0.005): slopes\n"
        "round off slowly, edges soften."),
    "rain": "Rain factor: 1 = today, 1.2 = 20 % more (default 1).",
    "save": "Number of states in between (default 4).",
    "cell": (
        "Raster size in model units (0 = automatic, about\n"
        "150 cells on the longer side)."),
    "result": "Terrain after 'years', same type as the input.",
    "states": "Terrain at the saved years.",
    "years_out": "Year of every state.",
    "change": (
        "The result coloured by change: red = worn down,\n"
        "blue = deposited."),
    "eroded": "Eroded volume in m3.",
    "deposited": "Deposited volume in m3.",
}
OUTPUT_NAMES = ["result", "states", "years_out", "change",
                "arrows_out", "film", "field", "eroded",
                "deposited", "info"]


def argb_of(rgb):
    c = np.asarray(rgb).astype(np.int64)
    return (255 << 24) | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]


def terrain_raster(t, cell):
    lo, hi = t.xyz[:, :2].min(0), t.xyz[:, :2].max(0)
    ras = Raster(lo, hi, cell, 400000)
    if t.kind == "mesh":
        V, T = t.xyz, triangles(t.faces)
        ras.z = raster_heights(V, T, ras.x0, ras.y0, ras.cell,
                               ras.nx, ras.ny)
    else:
        ras.from_points(t.xyz)
        have = ~np.isnan(ras.z)
        near = ndimage.binary_closing(have, iterations=2) | have
        ras.z = np.where(near, ras.filled(), np.nan)
    return ras


def transport_arrows(ras, zf, s, sp):
    """Arrows along the flow, length ~ sediment transport."""
    zm = zf * s
    cm = ras.cell * s
    ok = ~np.isnan(zm)
    filled, recv, order = flow_routing(np.where(ok, zm, np.nan),
                                       cm)
    acc = mfd_accumulate(filled, recv, order, ok * cm * cm, cm)
    acc = np.asarray(acc).reshape(zm.shape)
    zs = ndimage.gaussian_filter(np.where(ok, zm, np.nanmean(zm)),
                                 1.0)
    gy, gx = np.gradient(zs, cm)
    S = np.hypot(gx, gy)
    with np.errstate(invalid="ignore", divide="ignore"):
        ux, uy = -gx / S, -gy / S
        qs = acc * S ** 1.3
    qs[~ok | (S < 1e-4)] = np.nan
    v = qs[np.isfinite(qs)]
    if v.size == 0:
        return []
    q50, q98 = np.percentile(v, 50), np.percentile(v, 98)
    mag = np.log1p(qs / max(q50, 1e-12)) / \
        np.log1p(max(q98, 1e-12) / max(q50, 1e-12))
    xs, ys = ras.xs(), ras.ys()
    size = max(xs[-1] - xs[0], ys[-1] - ys[0])
    arr, _ = arrow_field(xs, ys, zf, ux, uy, mag, sp,
                         lift=size * 0.002, min_mag=0.15)
    return arr


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    t = load_terrain()
    if t is None:
        remark("Connect a point cloud or mesh to 'terrain'.")
        out["info"] = "Connect a terrain."
        return out
    s = m_per_unit()
    years = max(0.0, get_opt("years", 100.0, float))
    kt = max(0.0, get_opt("k", 1e-4, float))
    dif = max(0.0, get_opt("creep", 0.005, float))
    rainf = max(0.0, get_opt("rain", 1.0, float))
    save = max(0, min(20, get_opt("save", 4, int)))
    ext = float(np.ptp(t.xyz[:, :2], axis=0).max())
    cell = get_opt("cell", 0.0, float)
    if cell <= 0:
        cell = ext / 150.0
        if t.kind == "cloud":
            cell = max(cell, auto_res(t.xyz))
    ras = terrain_raster(t, cell)
    z0 = ras.z.copy()
    if np.isnan(z0).all():
        error("The terrain could not be sampled.")
        return out
    # the model works in metres
    zf, states, done = evolve(z0 * s, ras.cell * s, years, kt, dif,
                              rainf, save=max(save, 30))
    zf = zf / s
    all_states = [(yr, zs / s) for yr, zs in states]
    if save and len(all_states) > save:
        pick = np.linspace(0, len(all_states) - 1, save)
        states = [all_states[int(round(i))] for i in pick]
    else:
        states = all_states if save else []
    if done < years - 1e-6:
        warn("Stopped after {:.0f} of {:.0f} years (too many "
             "steps). Use a larger 'cell'.".format(done, years))
    dz = np.nan_to_num(zf - z0)
    out["field"] = field_publish({
        "name": "erosion change", "unit": "model units",
        "x0": float(ras.xs()[0]), "y0": float(ras.ys()[0]),
        "cell": float(ras.cell), "signed": True,
        "values": np.where(np.isnan(z0), np.nan, dz).astype(
            np.float32),
        "z": np.asarray(z0, np.float32)})
    a = (ras.cell * s) ** 2
    eroded = float(-dz[dz < 0].sum()) * a * s
    deposited = float(dz[dz > 0].sum()) * a * s

    def make_op(dzg):
        def op(xyz):
            return xyz[:, 2] + ras.sample(dzg, xyz[:, :2])
        return op
    res = run_operation(make_op(dz), "Erosion: {:.0f} years, k {:g}"
                        ", creep {:g}".format(done, kt, dif))
    for key in ("result", "info"):
        out[key] = res.get(key)
    tt = globals().get("TERRAIN")
    sts, yrs = [], []
    for yr, zs in states:
        d = np.nan_to_num(zs - z0)
        new = tt.xyz.copy()
        new[:, 2] += ras.sample(d, new[:, :2])
        if tt.kind == "mesh":
            sts.append(build_mesh(new, tt.faces, tt.argb))
        else:
            sts.append(make_cloud(new, tt.colors))
        yrs.append(round(yr, 1))
    out["states"] = sts
    out["years_out"] = yrs
    dv = ras.sample(dz, tt.xyz[:, :2])
    top = max(1e-6, float(np.abs(dv).max()))
    rgb = ramp(np.clip(0.5 + 0.5 * dv / top, 0, 1),
               [(0.0, (190, 40, 40)), (0.5, (240, 240, 235)),
                (1.0, (40, 80, 190))])
    new = tt.xyz.copy()
    new[:, 2] += dv
    if tt.kind == "mesh":
        out["change"] = build_mesh(new, tt.faces, argb_of(rgb))
    else:
        out["change"] = make_cloud(new, rgb_colors(
            rgb[:, 0], rgb[:, 1], rgb[:, 2]))
    sp = get_opt("arrows", 0.0, float)
    if sp >= 0:
        out["arrows_out"] = transport_arrows(ras, zf, s, sp)
    dzs = [np.zeros_like(z0)] + [np.nan_to_num(zs - z0)
                                 for _, zs in all_states] + [dz]
    yrs_f = [0.0] + [yr for yr, _ in all_states] + [done]
    lim = max(float(np.abs(dz).max()), 1e-9)
    out["film"] = film_publish({
        "name": "erosion", "unit": "years", "t0": 0.0,
        "t1": float(done), "layers": [{
            "type": "grid", "x0": ras.x0, "y0": ras.y0,
            "cell": ras.cell, "times": yrs_f,
            "z": np.asarray(z0, np.float32),
            "values": [d.astype(np.float32) for d in dzs],
            "pal": [(0.0, (164, 64, 40)), (0.5, (241, 236, 222)),
                    (1.0, (31, 45, 82))],
            "lo": -lim, "hi": lim, "cut": lim * 0.03,
            "gamma": 0.5,
            "alpha": 0.85}]})
    out["eroded"] = round(eroded, 2)
    out["deposited"] = round(deposited, 2)
    out["info"] = "\n".join([
        "{:.0f} years, raster {} x {}, cell {:.3f}".format(
            done, ras.nx, ras.ny, ras.cell),
        "eroded {:,.2f} m3, deposited {:,.2f} m3".format(
            eroded, deposited),
        "largest change {:.3f} m".format(top * s),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Erosion", DESCRIPTIONS)
