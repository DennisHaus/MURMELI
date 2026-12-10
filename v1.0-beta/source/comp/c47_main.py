

DESCRIPTIONS = dict(GEN_DESCRIPTIONS)
DESCRIPTIONS.update({
    "octaves": (
        "Detail layers 1-6 (default 1). More layers add\n"
        "finer bumps on top of the large forms."),
    "seed": "Random seed: another number gives another relief.",
})


def main():
    wl, a, fade, crvs, step, outside, rects = gen_params()
    octv = max(1, min(6, get_opt("octaves", 1, int)))
    seed = get_opt("seed", 1, int)

    def op(xyz):
        xy = xyz[:, :2]
        w = region_weight(xy, crvs, fade, step, outside)
        n = np.zeros(xyz.shape[0])
        amp, freq, norm = 1.0, 1.0, 0.0
        act = w > 0
        if act.any():
            for k in range(octv):
                n[act] += amp * perlin(xy[act, 0] * freq / wl,
                                       xy[act, 1] * freq / wl,
                                       seed + k)
                norm += amp
                amp *= 0.5
                freq *= 2.0
            n /= norm
        return xyz[:, 2] + a * n * w
    return run_operation(op, "Noise: wl {:g}, a {:g}, {} "
                         "layer(s)".format(wl, a, octv),
                         wl / (8.0 * 2 ** (octv - 1)), rects)


safe_run(main, "Noise", DESCRIPTIONS)
