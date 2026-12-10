

GEN_DESCRIPTIONS = {
    "crv": (
        "Closed boundary curve(s). Empty = whole terrain\n"
        "(List Access)."),
    "wl": "Wavelength in model units (default 16 m).",
    "a": "Amplitude (height) in model units (default 1 m).",
    "s": (
        "Transition width at the boundary in model units\n"
        "(default 8 m). Lies outside the curve, or inside\n"
        "with inside = True."),
    "inside": (
        "False = full effect up to the curve, the\n"
        "transition lies outside (default).\n"
        "True = the transition lies inside and the terrain\n"
        "is unchanged at the curve."),
}


def gen_params():
    s_ = m_per_unit()
    wl = max(1e-6, get_opt("wl", 16.0 / s_, float))
    a = get_opt("a", 1.0 / s_, float)
    fade = max(0.0, get_opt("s", 8.0 / s_, float))
    crvs = [c for c in load_curves("crv") if c.IsClosed]
    step = max(min(wl, fade if fade > 0 else wl) / 8.0, 1e-3)
    out = not get_inside()
    rects = region_rects(crvs, fade if out else 0.0)
    return wl, a, fade, crvs, step, out, rects


def perlin(x, y, seed=1):
    """2D gradient noise, values about -1..1."""
    rng = np.random.RandomState(seed)
    perm = rng.permutation(256)
    perm = np.concatenate([perm, perm])
    ang = rng.rand(256) * 2 * np.pi
    gx, gy = np.cos(ang), np.sin(ang)
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf = x - xi
    yf = y - yi
    xi &= 255
    yi &= 255

    def grad(h, dx, dy):
        return gx[h] * dx + gy[h] * dy

    def fade(t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    h00 = perm[perm[xi] + yi]
    h10 = perm[perm[xi + 1] + yi]
    h01 = perm[perm[xi] + yi + 1]
    h11 = perm[perm[xi + 1] + yi + 1]
    n00 = grad(h00, xf, yf)
    n10 = grad(h10, xf - 1, yf)
    n01 = grad(h01, xf, yf - 1)
    n11 = grad(h11, xf - 1, yf - 1)
    u = fade(xf)
    v = fade(yf)
    nx0 = n00 + u * (n10 - n00)
    nx1 = n01 + u * (n11 - n01)
    return (nx0 + v * (nx1 - nx0)) * 1.41
