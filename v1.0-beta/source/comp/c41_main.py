

DESCRIPTIONS = {
    "pt": "Centre point(s) of the hill or hollow (List Access).",
    "h": (
        "Height in model units: positive = hill,\n"
        "negative = hollow (default -1 m)."),
    "r": (
        "Radius in model units (default 0).\n"
        "inside = False: radius of the flat top or bottom,\n"
        "the slope lies outside.\n"
        "inside = True: outer radius, where the form meets\n"
        "the terrain."),
    "sa": (
        "Maximum slope angle in degrees (default 33).\n"
        "Sets how far the slope reaches."),
}


def main():
    s = m_per_unit()
    h = get_opt("h", -1.0 / s, float)
    r = max(0.0, get_opt("r", 0.0, float))
    sa = min(89.0, max(1.0, get_opt("sa", 33.0, float)))
    ins = get_inside()
    pts = load_points("pt")
    if not pts:
        remark("Connect one or more points to 'pt'.")
    if ins and r <= 0:
        warn("With inside = True, set 'r' (the outer radius).")
    L = abs(h) * math.pi / (2.0 * math.tan(math.radians(sa)))
    reach = r if ins else r + L
    regions = [(p.X - reach, p.Y - reach, p.X + reach,
                p.Y + reach) for p in pts]
    Li = min(L, r) if (ins and r > 0) else L
    detail = max(Li / 6.0, 1e-4)

    def op(xyz):
        dz = np.zeros(xyz.shape[0])
        for p in pts:
            d = np.hypot(xyz[:, 0] - p.X, xyz[:, 1] - p.Y) - r
            f = h * ramp_profile(d, L, ins, r)
            dz = np.maximum(dz, f) if h > 0 else np.minimum(dz, f)
        return xyz[:, 2] + dz
    return run_operation(
        op, "Relative Point: h {:g}, r {:g}, {:g} deg{}".format(
            h, r, sa, ", slope inside" if ins else ""),
        detail, regions)


safe_run(main, "Relative Point", DESCRIPTIONS)
