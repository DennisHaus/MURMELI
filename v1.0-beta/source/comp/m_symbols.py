

DESCRIPTIONS = {
    "places": (
        "Where the symbols go (List Access): points, circles\n"
        "or small closed curves, e.g. 'trees' of Site Plan.\n"
        "A symbol is set at the centre of each, as large as\n"
        "the place."),
    "symbol": (
        "Your symbol (List Access): curves, hatches, meshes or\n"
        "surfaces, drawn anywhere. Its bounding box is fitted\n"
        "to each place."),
    "size": (
        "Size factor (default 1 = the symbol is as wide as the\n"
        "circle or outline). For points: 1 = the symbol's own\n"
        "size."),
    "angle": "Rotation in degrees (default 0).",
    "random": (
        "True = every copy turned at random (with 'angle' as\n"
        "the start). Default False."),
    "spread": (
        "Random size variation, 0-1 (default 0): 0.2 = sizes\n"
        "between 80 % and 120 %."),
    "seed": "Seed of the random rotation and spread (default 1).",
    "symbols": "The placed symbols.",
    "centres": "Centre of every place.",
}
OUTPUT_NAMES = ["symbols", "centres", "info"]


def place_of(g):
    """-> (centre Point3d, size or None)."""
    p = to_point(g)
    if p is not None:
        return p, None
    try:
        bb = g.GetBoundingBox(True)
    except Exception:
        return None, None
    c = rg.Point3d((bb.Min.X + bb.Max.X) / 2.0,
                   (bb.Min.Y + bb.Max.Y) / 2.0,
                   (bb.Min.Z + bb.Max.Z) / 2.0)
    return c, max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    places = resolve(raw_items("places"))
    sym = resolve(raw_items("symbol"))
    if not places or not sym:
        remark("Connect 'places' (e.g. Site Plan 'trees') and a "
               "'symbol'.")
        out["info"] = "Connect places and a symbol."
        return out
    bb = None
    for g in sym:
        b = g.GetBoundingBox(True)
        bb = b if bb is None else rg.BoundingBox.Union(bb, b)
    sc_ = rg.Point3d((bb.Min.X + bb.Max.X) / 2.0,
                     (bb.Min.Y + bb.Max.Y) / 2.0, bb.Min.Z)
    s_size = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y, 1e-9)
    f = get_opt("size", 1.0, float)
    f = f if f > 0 else 1.0
    ang = math.radians(get_opt("angle", 0.0, float))
    rnd = get_opt("random", False, bool)
    spread = min(max(get_opt("spread", 0.0, float), 0.0), 1.0)
    rng = np.random.RandomState(get_opt("seed", 1, int))
    res, cen = [], []
    for g in places:
        c, size = place_of(g)
        if c is None:
            continue
        k = f * (size / s_size if size else 1.0)
        if spread > 0:
            k *= 1.0 + spread * (2.0 * rng.rand() - 1.0)
        a = ang + (rng.rand() * 2.0 * math.pi if rnd else 0.0)
        xf = rg.Transform.Translation(rg.Vector3d(c.X, c.Y, c.Z))
        xf = rg.Transform.Multiply(xf, rg.Transform.Rotation(
            a, rg.Vector3d.ZAxis, rg.Point3d.Origin))
        xf = rg.Transform.Multiply(xf, rg.Transform.Scale(
            rg.Point3d.Origin, k))
        xf = rg.Transform.Multiply(xf, rg.Transform.Translation(
            rg.Vector3d(-sc_.X, -sc_.Y, -sc_.Z)))
        for s_ in sym:
            d = s_.Duplicate()
            d.Transform(xf)
            res.append(d)
        cen.append(c)
    out["symbols"] = res
    out["centres"] = cen
    out["info"] = "{} symbols at {} places".format(len(res),
                                                   len(cen))
    return out


safe_run(main, "Symbols", DESCRIPTIONS)
