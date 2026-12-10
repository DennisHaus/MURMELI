

DESCRIPTIONS = dict(WATER_DESCRIPTIONS)
DESCRIPTIONS.update({
    "wet": (
        "Wetness index from which the ground counts as wet\n"
        "(default 0 = automatic, the wettest 20 % of the\n"
        "site). Typical: below 6 dry, 6-9 medium, above 9\n"
        "wet, in hollows and valley floors above 11."),
    "mesh": "Your terrain coloured by the wetness index.",
    "wet_zones": "Outlines of the wet zones as smooth curves.",
    "share": "Share of the site that counts as wet, in %.",
    "legend": "Legend of the colours.",
})
OUTPUT_NAMES = ["mesh", "wet_zones", "share", "legend", "info"]
PAL_WET = [(0.0, (236, 226, 198)), (0.35, (214, 222, 170)),
           (0.6, (120, 186, 160)), (0.8, (60, 130, 190)),
           (1.0, (20, 50, 120))]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    w = water_setup()
    if w is None:
        out["info"] = "Connect a terrain."
        return out
    g, ok = w["g"], w["ok"]
    cm = g.cell * w["s"]
    tb = tan_slope(w["zz"], g.cell)
    twi = wetness_index(w["acc"].reshape(w["zz"].shape), cm, tb)
    # ponds are wet by definition
    for b in w["basins"]:
        twi[b["mask"]] = max(float(twi[b["mask"]].max()),
                             float(np.nanpercentile(twi[ok], 99)))
    twi[~ok] = np.nan
    lo = float(np.nanpercentile(twi, 2))
    hi = float(np.nanpercentile(twi, 98))
    thr = get_opt("wet", 0.0, float)
    if thr <= 0:
        thr = float(np.nanpercentile(twi, 80))
    out["mesh"] = colored_terrain(
        w, np.nan_to_num(twi, nan=lo),
        lambda v: ramp_cols(v, lo, hi, PAL_WET))
    f = ndimage.gaussian_filter(
        (np.nan_to_num(twi, nan=lo) >= thr).astype(float), 1.0)
    f[~ok] = np.nan
    out["wet_zones"] = smooth_curves(w, f, 0.5, rounds=2,
                                     min_len=6)
    share = float((twi[ok] >= thr).mean()) * 100.0
    out["share"] = round(share, 1)
    out["legend"] = legend_ramp("wetness index", lo, hi, "",
                                PAL_WET,
                                ["dry (paper) to wet (blue)"])
    out["info"] = "\n".join([
        "wetness index {:.1f} - {:.1f}".format(lo, hi),
        "wet from {:.1f}: {:.0f} % of the site".format(thr, share),
        "raster {} x {}, cell {:.3f}".format(g.nx, g.ny, g.cell),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Wetness", DESCRIPTIONS)
