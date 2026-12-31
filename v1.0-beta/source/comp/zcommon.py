

DESCRIPTIONS = {
    "pts": "Point cloud(s) or points (List Access).",
    "crv": (
        "Closed curve(s) in plan. Points inside or on the\n"
        "curve count (List Access). Empty = all points."),
    "z_max": "Highest z-value.",
    "z_min": "Lowest z-value.",
    "pt_max": "The highest point.",
    "pt_min": "The lowest point.",
    "difference": "Height between the two, z_max - z_min.",
    "count": "Number of points inside the curve(s).",
}
OUTPUT_NAMES = ["z_max", "z_min", "pt_max", "pt_min",
                "difference", "count", "info"]


def main():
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
    hi = idx[np.argmax(xyz[idx, 2])]
    lo = idx[np.argmin(xyz[idx, 2])]
    out["z_max"], out["z_min"] = float(xyz[hi, 2]), \
        float(xyz[lo, 2])
    out["pt_max"] = rg.Point3d(*xyz[hi].tolist())
    out["pt_min"] = rg.Point3d(*xyz[lo].tolist())
    out["difference"] = out["z_max"] - out["z_min"]
    out["count"] = int(idx.size)
    out["info"] = "z = {:.3f} to {:.3f}, {:.3f} apart, {:,} points" \
        .format(out["z_min"], out["z_max"], out["difference"],
                idx.size)
    return out
