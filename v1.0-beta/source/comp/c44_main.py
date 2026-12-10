

DESCRIPTIONS = dict(ABS_DESCRIPTIONS)
DESCRIPTIONS.update({
    "pt": (
        "Level point(s). The z-value of each point is the\n"
        "new terrain height there (List Access)."),
    "r": (
        "Radius in model units (default 0).\n"
        "inside = False: radius of the flat level, the\n"
        "embankment lies outside.\n"
        "inside = True: outer radius, the embankment lies\n"
        "inside and meets the terrain there."),
})


def abs_pad(t, slope, reach, zr_extra=0.0):
    """How far an embankment can reach, for refinement."""
    if reach > 0:
        return reach
    zr = float(np.ptp(t.xyz[:, 2])) + zr_extra
    return zr / max(slope, 1e-6)


def main():
    r = max(0.0, get_opt("r", 0.0, float))
    sa, slope, reach, mode = abs_params()
    ins = get_inside()
    pts = load_points("pt")
    if not pts:
        remark("Connect one or more points to 'pt'.")
    if ins and r <= 0:
        warn("With inside = True, set 'r' (the outer radius).")

    def regions(t):
        pad = r if ins else r + min(abs_pad(t, slope, reach),
                                    3.0 * max(r, 1e-3))
        return [(p.X - pad, p.Y - pad, p.X + pad, p.Y + pad)
                for p in pts]

    def op(xyz):
        z = xyz[:, 2].copy()
        for p in pts:
            d = np.hypot(xyz[:, 0] - p.X, xyz[:, 1] - p.Y)
            tz = np.full(z.shape, p.Z)
            if ins:
                z = absolute_inside(z, tz, r - d, slope, mode)
            else:
                e = np.maximum(0.0, d - r)
                z = absolute(z, tz, e, slope, reach, mode)
        return z
    detail = r / 6.0 if r > 0 else None
    return run_operation(
        op, "Absolute Point: r {:g}, {:g} deg, {}{}".format(
            r, sa, MODE_NAMES[mode],
            ", embankment inside" if ins else ""),
        detail, regions)


safe_run(main, "Absolute Point", DESCRIPTIONS)
