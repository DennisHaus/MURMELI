

DESCRIPTIONS = {
    "cloud": "Point cloud(s) or points (List Access).",
    "pct": "Share of points to keep in percent (default 50).",
    "n": "Number of points to keep. Overrides 'pct' if set.",
    "mode": (
        "0 = random (default)\n"
        "1 = even: about one point per grid cell, keeps the\n"
        "    density uniform"),
    "seed": "Random seed: the same seed gives the same result.",
    "cloud_out": "Thinned point cloud (colours kept).",
    "count": "Number of points kept.",
}
OUTPUT_NAMES = ["cloud_out", "count", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("cloud")
    if xyz is None:
        remark("Connect a point cloud to 'cloud'.")
        out["info"] = "Connect points."
        return out
    total = xyz.shape[0]
    n = get_opt("n", 0, int)
    if n <= 0:
        pct = min(100.0, max(0.0, get_opt("pct", 50.0, float)))
        n = int(round(total * pct / 100.0))
    n = max(0, min(total, n))
    rng = np.random.RandomState(get_opt("seed", 1, int))
    if get_opt("mode", 0, int) == 1 and n < total:
        lo, hi = xyz[:, :2].min(0), xyz[:, :2].max(0)
        area = max(float(np.prod(np.maximum(hi - lo, 1e-9))), 1e-9)
        cell = math.sqrt(area / max(n, 1))
        key = (np.floor((xyz[:, 0] - lo[0]) / cell) * 1e6
               + np.floor((xyz[:, 1] - lo[1]) / cell))
        perm = rng.permutation(total)
        _, first = np.unique(key[perm], return_index=True)
        idx = np.sort(perm[first])
    else:
        idx = np.sort(rng.choice(total, n, replace=False))
    out["cloud_out"] = make_cloud(
        xyz[idx], colors, idx if colors is not None else None)
    out["count"] = int(idx.size)
    out["info"] = "{:,} of {:,} points kept".format(idx.size, total)
    return out


safe_run(main, "Thinner", DESCRIPTIONS)
