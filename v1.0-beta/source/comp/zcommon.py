

DESCRIPTIONS = {
    "pts": "Point cloud(s) or points (List Access).",
    "crv": (
        "Closed curve(s) in plan. Points inside or on the\n"
        "curve count (List Access). Empty = all points."),
    "z": "The z-value found.",
    "pt": "The point with this z-value.",
    "count": "Number of points inside the curve(s).",
}
OUTPUT_NAMES = ["z", "pt", "count", "info"]


def z_extreme(take_max):
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, _ = load_cloud("pts")
    if xyz is None:
        remark("Connect points to 'pts'.")
        out["info"] = "Connect points."
        return out
    sel = np.ones(xyz.shape[0], dtype=bool)
    crvs = [c for c in load_curves("crv") if c.IsClosed]
    if crvs:
        sel[:] = False
        size = max(np.ptp(xyz[:, 0]), np.ptp(xyz[:, 1]), 1e-6)
        for c in crvs:
            poly = curve_polyline(c, size / 2000.0)
            d, _ = seg_nearest(xyz[:, :2], poly)
            sel |= in_poly(xyz[:, :2], poly) | (d <= tol())
    idx = np.flatnonzero(sel)
    if idx.size == 0:
        warn("No points inside the curve(s).")
        out["info"] = "No points inside."
        out["count"] = 0
        return out
    k = idx[np.argmax(xyz[idx, 2]) if take_max
            else np.argmin(xyz[idx, 2])]
    out["z"] = float(xyz[k, 2])
    out["pt"] = rg.Point3d(*xyz[k].tolist())
    out["count"] = int(idx.size)
    out["info"] = "{} z = {:.3f} from {:,} points".format(
        "max" if take_max else "min", out["z"], idx.size)
    return out
