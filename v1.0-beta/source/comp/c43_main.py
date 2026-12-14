

DESCRIPTIONS = {
    "crv": "Closed boundary curve(s) (List Access).",
    "h": (
        "Height in model units: positive = raise,\n"
        "negative = lower (default -1 m)."),
    "sa": (
        "Maximum slope angle in degrees at the edge\n"
        "(default 33)."),
    "level": LEVEL_DESC,
}


def main():
    s = m_per_unit()
    h = get_opt("h", -1.0 / s, float)
    sa = min(89.0, max(1.0, get_opt("sa", 33.0, float)))
    ins = get_inside()
    crvs = [c for c in load_curves("crv") if c.IsClosed]
    if not crvs:
        remark("Connect one or more closed curves to 'crv'.")
    lv, hl = get_level()
    if lv:
        if hl is None:
            return run_operation(lambda xyz: xyz[:, 2], "")
        slope = math.tan(math.radians(sa))
        polys = [curve_polyline(c, 1.0) for c in crvs]
        polys = [curve_polyline(c, max(
            float(np.ptp(q[:, :2], axis=0).max()) / 400.0, 1e-3))
            for c, q in zip(crvs, polys)]

        def regions_lv(t):
            return curves_rect(polys, 0.0 if ins else
                               level_pad(t, hl, slope))

        def op_lv(xyz):
            z = xyz[:, 2].copy()
            tz = np.full(z.shape, hl)
            zmin, zmax = float(z.min()), float(z.max())
            pad = max(abs(hl - zmin), abs(hl - zmax)) / slope
            xy = xyz[:, :2]
            for poly in polys:
                nr = bbox_near(xy, poly, 0.0 if ins else pad)
                if not nr.any():
                    continue
                isin = in_poly(xy[nr], poly)
                d, _ = seg_nearest(xy[nr], poly)
                if ins:
                    z[nr] = absolute_inside(
                        z[nr], tz[nr], np.where(isin, d, -d),
                        slope, 0)
                else:
                    z[nr] = absolute(z[nr], tz[nr],
                                     np.where(isin, 0.0, d),
                                     slope, 0.0, 0)
            return z
        return run_operation(
            op_lv, "Relative Area, level at {:g}: {:g} deg, "
            "slope {}".format(hl, sa, "inside" if ins else
                              "outside"), None, regions_lv)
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
