

DESCRIPTIONS = {
    "crv": "Closed boundary curve(s) (List Access).",
    "h": (
        "Height in model units: positive = raise,\n"
        "negative = lower (default -1 m)."),
    "sa": (
        "Maximum slope angle in degrees at the edge\n"
        "(default 33)."),
}


def main():
    s = m_per_unit()
    h = get_opt("h", -1.0 / s, float)
    sa = min(89.0, max(1.0, get_opt("sa", 33.0, float)))
    ins = get_inside()
    crvs = [c for c in load_curves("crv") if c.IsClosed]
    if not crvs:
        remark("Connect one or more closed curves to 'crv'.")
    L = abs(h) * math.pi / (2.0 * math.tan(math.radians(sa)))
    step = max(L / 4.0, 1e-3)
    polys = [curve_polyline(c, step) for c in crvs]
    reach = 0.0 if ins else L
    regions = curves_rect(polys, reach)

    def op(xyz):
        dz = np.zeros(xyz.shape[0])
        xy = xyz[:, :2]
        for poly in polys:
            near = bbox_near(xy, poly, reach)
            if not near.any():
                continue
            sub = xy[near]
            isin = in_poly(sub, poly)
            d, _ = seg_nearest(sub, poly)
            # signed distance: negative inside the curve
            sd_ = np.where(isin, -d, d)
            f = np.zeros(xyz.shape[0])
            f[near] = h * ramp_profile(sd_, L, ins, 0.0)
            dz = np.maximum(dz, f) if h > 0 else np.minimum(dz, f)
        return xyz[:, 2] + dz
    return run_operation(
        op, "Relative Area: h {:g}, {:g} deg, slope {}".format(
            h, sa, "inside" if ins else "outside"),
        max(L / 6.0, 1e-4), regions)


safe_run(main, "Relative Area", DESCRIPTIONS)
