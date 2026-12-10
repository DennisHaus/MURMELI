

DESCRIPTIONS = {
    "crv": (
        "Closed boundary curve(s). Empty = whole terrain\n"
        "(List Access)."),
    "r": (
        "Smoothing radius in model units (default 2 m).\n"
        "Larger = removes larger forms."),
    "k": "Strength 0-1 (default 1 = full smoothing).",
    "s": (
        "Transition width at the boundary in model units\n"
        "(default 2 m). Lies outside the curve, or inside\n"
        "with inside = True."),
}


def main():
    s_ = m_per_unit()
    r = max(1e-6, get_opt("r", 2.0 / s_, float))
    k = min(1.0, max(0.0, get_opt("k", 1.0, float)))
    fade = max(0.0, get_opt("s", 2.0 / s_, float))
    crvs = [c for c in load_curves("crv") if c.IsClosed]
    outside = not get_inside()
    cache = {}

    def op(xyz):
        if "ras" not in cache:
            base = globals().get("BASE_XYZ", xyz)
            cell = max(r / 4.0, auto_res(base) / 2.0)
            lo = base[:, :2].min(0) - r
            hi = base[:, :2].max(0) + r
            ras = Raster(lo, hi, cell).from_points(base)
            sig = r / ras.cell / 2.0
            zs = ndimage.gaussian_filter(ras.filled(), sig,
                                         mode="nearest")
            cache["ras"] = (ras, zs)
        ras, zs = cache["ras"]
        xy = xyz[:, :2]
        w = region_weight(xy, crvs, fade, max(r / 4.0, 1e-3),
                          outside) * k
        zt = ras.sample(zs, xy)
        return xyz[:, 2] + w * (zt - xyz[:, 2])
    return run_operation(op, "Smooth: r {:g}, strength {:g}".format(
        r, k))


safe_run(main, "Smooth", DESCRIPTIONS)
