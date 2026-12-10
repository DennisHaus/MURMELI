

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
