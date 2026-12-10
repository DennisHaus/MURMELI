

DESCRIPTIONS = dict(GEN_DESCRIPTIONS)
DESCRIPTIONS.update({
    "angle": (
        "Direction of the wave crests in degrees,\n"
        "counterclockwise (default 0 = crests along y).\n"
        "With slope = True: turn away from the contour\n"
        "lines by this angle."),
})


def main():
    wl, a, fade, crvs, step, outside, rects = gen_params()
    ang = math.radians(get_opt("angle", 0.0, float))
    follow = get_opt("slope", False, bool)
    cx, cy = math.cos(ang), math.sin(ang)

    def op(xyz):
        xy = xyz[:, :2]
        w = region_weight(xy, crvs, fade, step, outside)
        if follow:
            fr = slope_frame(wl)
            u = math.cos(ang) * fr.u(xy) + math.sin(ang) * fr.v(xy)
        else:
            u = xy[:, 0] * cx + xy[:, 1] * cy
        return xyz[:, 2] + a * np.sin(2 * np.pi * u / wl) * w
    return run_operation(
        op, "Wave: wl {:g}, a {:g}{}".format(
            wl, a, ", following the slope" if follow else ""),
        wl / 10.0, rects)


safe_run(main, "Wave", DESCRIPTIONS)
