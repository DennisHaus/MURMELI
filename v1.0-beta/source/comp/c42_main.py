

DESCRIPTIONS = {
    "crv": "Path curve(s), any shape (List Access).",
    "h": (
        "Height in model units: positive = ridge,\n"
        "negative = trench (default -1 m)."),
    "w": (
        "Width in model units (default 0).\n"
        "inside = False: width of the full height, the\n"
        "slopes lie outside.\n"
        "inside = True: total width, where the form meets\n"
        "the terrain."),
    "sa": "Maximum slope angle in degrees (default 33).",
    "level": LEVEL_DESC,
}


def main():
    s = m_per_unit()
    h = get_opt("h", -1.0 / s, float)
    w = max(0.0, get_opt("w", 0.0, float))
    sa = min(89.0, max(1.0, get_opt("sa", 33.0, float)))
    ins = get_inside()
    crvs = load_curves("crv")
    if not crvs:
        remark("Connect one or more curves to 'crv'.")
    if ins and w <= 0:
        warn("With inside = True, set 'w' (the total width).")
    lv, hl = get_level()
    if lv:
        if hl is None:
            return run_operation(lambda xyz: xyz[:, 2], "")
        slope = math.tan(math.radians(sa))
        half = w / 2.0
        polys = [curve_polyline(c, max(half / 4.0, 1e-3)
                                if half > 0 else 1.0)
                 for c in crvs]

        def regions_lv(t):
            pad = half if ins else half + level_pad(t, hl, slope)
            return curves_rect(polys, pad)

        def op_lv(xyz):
            z = xyz[:, 2].copy()
            tz = np.full(z.shape, hl)
            zmin, zmax = float(z.min()), float(z.max())
            pad = max(abs(hl - zmin), abs(hl - zmax)) / slope
            for poly in polys:
                nr = bbox_near(xyz[:, :2], poly, half + pad)
                if not nr.any():
                    continue
                d, _ = seg_nearest(xyz[nr, :2], poly)
                if ins:
                    z[nr] = absolute_inside(z[nr], tz[nr], half - d,
                                            slope, 0)
                else:
                    z[nr] = absolute(z[nr], tz[nr],
                                     np.maximum(0.0, d - half),
                                     slope, 0.0, 0)
            return z
        return run_operation(
            op_lv, "Relative Path, level at {:g}: w {:g}, "
            "{:g} deg".format(hl, w, sa),
            half / 3.0 if half > 0 else None, regions_lv)
    L = abs(h) * math.pi / (2.0 * math.tan(math.radians(sa)))
    half = w / 2.0
    Li = min(L, half) if (ins and half > 0) else L
    step = max(min(Li, w) / 4.0 if w > 0 else Li / 4.0, 1e-3)
    polys = [curve_polyline(c, step) for c in crvs]
    reach = half if ins else half + L
    regions = curves_rect(polys, reach)

    def op(xyz):
        dz = np.zeros(xyz.shape[0])
        xy = xyz[:, :2]
        for poly in polys:
            near = bbox_near(xy, poly, reach)
            if not near.any():
                continue
            d, _ = seg_nearest(xy[near], poly)
            f = np.zeros(xyz.shape[0])
            f[near] = h * ramp_profile(d - half, L, ins, half)
            dz = np.maximum(dz, f) if h > 0 else np.minimum(dz, f)
        return xyz[:, 2] + dz
    return run_operation(
        op, "Relative Path: h {:g}, w {:g}, {:g} deg{}".format(
            h, w, sa, ", slope inside" if ins else ""),
        max(Li / 6.0, 1e-4), regions)


safe_run(main, "Relative Path", DESCRIPTIONS)
