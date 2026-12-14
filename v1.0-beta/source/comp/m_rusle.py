

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update(SURF_DESCRIPTIONS)
DESCRIPTIONS.update({
    "origin": (
        "LV95 coordinates of the model origin (the 'shift'\n"
        "of the import). With it, the roads of swissTLM3D\n"
        "are fetched from geo.admin.ch and count as paved."),
    "cover": (
        "Your terrain coloured by land cover: forest,\n"
        "shrubs, meadow, field, road, building, water."),
    "r": (
        "Rain erosivity R in MJ mm / (ha h yr). Default 1150,\n"
        "about the Swiss mean (Schmidt et al. 2016); higher\n"
        "in the Ticino and along the northern Alps."),
    "k": (
        "Soil erodibility K in t ha h / (ha MJ mm). Default\n"
        "0.033, the Swiss mean. Sand ~0.01, loam ~0.04,\n"
        "silt ~0.06."),
    "c": (
        "Cover factor C of open fields and, without\n"
        "'surface', of the whole site (default 0.1).\n"
        "Bare soil 1, maize ~0.3, arable mixed ~0.1,\n"
        "meadow ~0.01, forest ~0.001, paved 0."),
    "zones": "Closed curves with another cover (List Access).",
    "zone_c": "C for every zone, in the same order (List Access).",
    "p": (
        "Support practice P (default 1). Contour tillage\n"
        "~0.6, terraces ~0.2."),
    "limit": (
        "Soil loss in t/ha/yr from which an area is outlined\n"
        "(default 4)."),
    "lmax": (
        "Longest slope length that counts, in m (default\n"
        "300). Beyond, water gathers in channels; RUSLE\n"
        "covers sheet and rill erosion only."),
    "mesh": "Your terrain coloured by soil loss classes.",
    "risk_zones": "Outlines of the areas above 'limit'.",
    "loss": "Total soil loss of the site in t per year.",
    "mean": "Mean soil loss in t/ha/yr.",
    "arrows": (
        "Spacing of arrows in model units (default 0 =\n"
        "none): arrows point downhill, the way the soil is\n"
        "carried, and grow with the soil loss."),
    "arrows_out": "Arrows of the soil carried downhill.",
    "field": (
        "Soil loss as a raster for Hachures 'field': strokes\n"
        "become heavier where more soil is lost."),
    "legend": "Classes and colours.",
})
OUTPUT_NAMES = ["mesh", "cover", "risk_zones", "arrows_out",
                "field", "loss", "mean",
                "legend",
                "info"]
BREAKS = [1.0, 2.0, 4.0, 8.0, 16.0]
COLS = [(120, 180, 90), (190, 215, 110), (245, 225, 110),
        (245, 170, 70), (225, 95, 50), (150, 30, 40)]
SEALED = (205, 205, 200)
NAMES = ["< 1", "1 - 2", "2 - 4", "4 - 8", "8 - 16", "> 16"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok, zz = w["g"], w["ok"], w["zz"]
    cm = g.cell * w["s"]
    R = max(0.0, get_opt("r", 1150.0, float))
    K = max(0.0, get_opt("k", 0.033, float))
    P = max(0.0, get_opt("p", 1.0, float))
    c_field = max(0.0, get_opt("c", 0.1, float))
    cover = surface_cover(w)
    roads = None
    lines = []
    if cover is not None:
        try:
            roads = tlm_roads(w, cover)
        except Exception as e:
            warn("swissTLM3D roads not loaded ({}).".format(e))
        cvals = [c_field if cv is None else cv
                 for _, _, cv, _ in SURF]
        base = np.asarray(cvals)[cover]
        sealed = cover >= 4
    else:
        base = np.full(zz.shape, c_field)
        sealed = np.zeros(zz.shape, dtype=bool)
    C, nz = zone_raster(w, "zones", "zone_c", np.nan)
    zoned = ~np.isnan(C)
    C = np.where(zoned, C, base)
    sealed &= ~zoned
    tb = tan_slope(zz, g.cell)
    acc = w["acc"].reshape(zz.shape)
    if sealed.any():
        # roofs and roads drain their water: it does not run on
        wgt = np.where(ok & ~sealed, w["cell_m2"], 0.0)
        acc = mfd_accumulate(w["filled"], w["recv"], w["order"],
                             wgt, g.cell).reshape(zz.shape)
        acc = np.maximum(acc, w["cell_m2"])
    LS = ls_factor(acc, cm, tb,
                   max(10.0, get_opt("lmax", 300.0, float)))
    A = R * K * LS * C * P
    # no soil is lost under standing water or on sealed ground
    A[w["basin_lab"] > 0] = 0.0
    A[~ok | sealed] = 0.0
    soil = ok & ~sealed
    ha = w["cell_m2"] / 10000.0
    loss = float(A[soil].sum()) * ha
    mean = loss / max(float(soil.sum()) * ha, 1e-9)
    rgb = class_cols(A, BREAKS, COLS).astype(float)
    rgb[sealed] = SEALED
    out["mesh"] = colored_terrain_rgb(w, rgb)
    if cover is not None:
        out["cover"] = colored_terrain_rgb(w, cover_rgb(cover))
    lim = max(0.0, get_opt("limit", 4.0, float))
    f = ndimage.gaussian_filter((A >= lim).astype(float), 1.0)
    f[~ok] = np.nan
    out["risk_zones"] = smooth_curves(w, f, 0.5, rounds=2,
                                      min_len=6)
    out["field"] = field_publish({
        "name": "soil loss", "unit": "t/ha/yr",
        "x0": float(g.xs[0]), "y0": float(g.ys[0]),
        "cell": float(g.cell), "signed": False,
        "values": np.where(soil, A, np.nan).astype(np.float32),
        "z": np.where(ok, zz, np.nan).astype(np.float32)})
    asp = get_opt("arrows", 0.0, float)
    if asp > 0:
        zs = ndimage.gaussian_filter(np.where(ok, zz, np.nanmean(
            zz)), 1.0)
        gy, gx = np.gradient(zs, g.cell)
        n = np.maximum(np.hypot(gx, gy), 1e-12)
        a50 = max(float(np.percentile(A[soil], 50)), 1e-6) \
            if soil.any() else 1.0
        a98 = max(float(np.percentile(A[soil], 98)), a50 * 1.01) \
            if soil.any() else 2.0
        mag = np.log1p(A / a50) / np.log1p(a98 / a50)
        mag = np.where(soil & (A > 0), mag, np.nan)
        size = max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
        arr, _ = arrow_field(g.xs, g.ys, zz, -gx / n, -gy / n, mag,
                             asp, lift=size * 0.002, min_mag=0.1)
        out["arrows_out"] = arr
    out["loss"] = round(loss, 2)
    out["mean"] = round(mean, 2)
    cls = np.searchsorted(BREAKS, A[soil], side="right")
    items = [(COLS[k_], "{}  ({:.0f} %)".format(
        nm, 100.0 * float((cls == k_).mean())))
        for k_, nm in enumerate(NAMES)]
    if sealed.any():
        items.append((SEALED, "sealed, no soil  ({:.0f} %)".format(
            100.0 * float(sealed[ok].mean()))))
    leg = legend_classes("soil loss", items, "t/ha/yr")
    if cover is not None:
        cits = []
        for j, (nm, rgb_, cv, _) in enumerate(SURF):
            sh = float((cover[ok] == j).mean())
            if sh > 0:
                cits.append((rgb_, "{}  C {:g}  ({:.0f} %)".format(
                    nm, c_field if cv is None else cv, 100 * sh)))
        leg += "\n\n" + legend_classes("land cover", cits)
    out["legend"] = leg
    src = "scan" + (", {} TLM roads".format(roads)
                    if roads else "") if cover is not None \
        else "{:g}".format(c_field)
    out["info"] = "\n".join([
        "soil loss {:,.1f} t/yr, mean {:.2f} t/ha/yr".format(
            loss, mean),
        "above {:g} t/ha/yr: {:.0f} % of the soil".format(
            lim, 100.0 * float((A[soil] >= lim).mean())),
        "R {:g}, K {:g}, P {:g}, C from {}, {} zone(s)".format(
            R, K, P, src, nz),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
    ])
    return out


safe_run(main, "Erosion Risk", DESCRIPTIONS)
