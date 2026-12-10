

DESCRIPTIONS = dict(ABS_DESCRIPTIONS)
DESCRIPTIONS.update({
    "crv": (
        "3D path curve(s). The curve's own height is the\n"
        "new terrain height along it. Draw it in 3D or\n"
        "project it onto the terrain first (List Access)."),
    "w": (
        "Width in model units (default 2 m).\n"
        "inside = False: width of the level path, the\n"
        "embankments lie outside.\n"
        "inside = True: total width, the embankments lie\n"
        "inside and meet the terrain at its edges."),
})


def main():
    s = m_per_unit()
    w = max(0.0, get_opt("w", 2.0 / s, float))
    sa, slope, reach, mode = abs_params()
    ins = get_inside()
    crvs = load_curves("crv")
    if not crvs:
        remark("Connect one or more curves to 'crv'.")
    step = max(w / 4.0, 0.25 / s)
    polys = [curve_polyline(c, step) for c in crvs]
    half = w / 2.0

    def pad_of(z):
        if ins:
            return half
        zr = float(np.ptp(z)) + max(
            [float(np.ptp(p[:, 2])) for p in polys] or [0]) + 1
        return half + (reach if reach > 0 else zr / slope)

    def regions(t):
        return curves_rect(polys, min(pad_of(t.xyz[:, 2]),
                                      half + 3.0 * max(w, 1e-3)))

    def op(xyz):
        z = xyz[:, 2].copy()
        xy = xyz[:, :2]
        pad = pad_of(z)
        for poly in polys:
            near = bbox_near(xy, poly, pad)
            if not near.any():
                continue
            d, zt = seg_nearest(xy[near], poly)
            if ins:
                z[near] = absolute_inside(z[near], zt, half - d,
                                          slope, mode)
            else:
                e = np.maximum(0.0, d - half)
                z[near] = absolute(z[near], zt, e, slope, reach,
                                   mode)
        return z
    return run_operation(
        op, "Absolute Path: w {:g}, {:g} deg, {}{}".format(
            w, sa, MODE_NAMES[mode],
            ", embankment inside" if ins else ""),
        max(w / 6.0, 1e-4) if w > 0 else None, regions)


safe_run(main, "Absolute Path", DESCRIPTIONS)
