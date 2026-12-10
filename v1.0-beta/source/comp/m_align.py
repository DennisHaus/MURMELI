

DESCRIPTIONS = {
    "scan": "Scanned point cloud (List Access, GeometryBase).",
    "target": (
        "Terrain the scan belongs to: point cloud or mesh\n"
        "(List Access, GeometryBase)."),
    "scale": (
        "Scale denominator of the physical model, e.g. 500\n"
        "for 1:500. The scan is enlarged by this factor\n"
        "(default 1 = scan already at real size)."),
    "zex": (
        "Vertical exaggeration used for the physical model\n"
        "(default 1). Heights are divided by it."),
    "src_pts": (
        "Optional: 3 or more points picked on the scan\n"
        "(corners, peaks), after scaling is not needed:\n"
        "pick them on the raw scan (List Access)."),
    "dst_pts": (
        "The same points on the terrain, in the same order\n"
        "(List Access)."),
    "icp": (
        "True = refine the fit automatically (ICP, default).\n"
        "Without point pairs, the start is found by trying\n"
        "rotations about z."),
    "max_d": (
        "Points farther than this from the terrain are\n"
        "ignored when fitting (0 = automatic)."),
    "aligned": "Scan on the terrain, colours kept.",
    "xform": "Transformation used (also for other geometry).",
    "rms": "Remaining mean deviation after fitting, in m.",
}
OUTPUT_NAMES = ["aligned", "xform", "rms", "info"]


def target_points(name):
    xyz, _ = load_cloud(name)
    if xyz is not None:
        return xyz
    m = load_mesh(name, False)
    if m is None:
        return None
    V, T = mesh_tris(m)
    cen = (V[T[:, 0]] + V[T[:, 1]] + V[T[:, 2]]) / 3.0
    return np.vstack([V, cen])


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    scan, colors = load_cloud("scan")
    tgt = target_points("target")
    if scan is None or tgt is None:
        remark("Connect a scan and a target terrain.")
        out["info"] = "Connect scan and target."
        return out
    scale = get_opt("scale", 1.0, float) or 1.0
    zex = get_opt("zex", 1.0, float) or 1.0
    S = np.diag([scale, scale, scale / zex, 1.0])
    rng = np.random.RandomState(1)
    sub = scan[rng.choice(scan.shape[0], min(scan.shape[0], 30000),
                          replace=False)]
    tsub = tgt[rng.choice(tgt.shape[0], min(tgt.shape[0], 400000),
                          replace=False)]
    tree = cKDTree(tsub)
    src_s = apply(S, sub)
    a, b = load_points("src_pts"), load_points("dst_pts")
    how = []
    if len(a) >= 3 and len(a) == len(b):
        P = apply(S, np.array([[p.X, p.Y, p.Z] for p in a]))
        Q = np.array([[p.X, p.Y, p.Z] for p in b])
        R, t, _ = kabsch(P, Q)
        M0 = to_matrix(R, t)
        how.append("{} point pairs".format(len(a)))
    else:
        if a or b:
            warn("Point pairs need 3 or more points on both inputs, "
                 "in the same order; they were ignored.")
        M0 = None
        how.append("automatic start (rotation and position search)")
    md = get_opt("max_d", 0.0, float)
    if md <= 0:
        ext = np.ptp(tsub, axis=0)
        md = 0.05 * float(max(ext[0], ext[1]))
    if M0 is None:
        M, rms, used = auto_align(src_s, tree, tsub, md)
        how.append("ICP on {:,} points".format(used))
    elif get_opt("icp", True, bool):
        M, rms, used = icp_refine(src_s, tree, tsub, M0, 50, md)
        how.append("ICP on {:,} points".format(used))
    else:
        M = M0
        d, _ = tree.query(apply(M, src_s))
        rms = float(np.sqrt((d ** 2).mean()))
    total = M @ S
    out["aligned"] = make_cloud(apply(total, scan), colors)
    out["xform"] = rg_transform(total)
    out["rms"] = round(rms * m_per_unit(), 4)
    out["info"] = "\n".join([
        "scale 1:{:g}, zex {:g}".format(scale, zex),
        "fit: " + ", ".join(how),
        "remaining deviation (rms): {:.4f} m".format(out["rms"]),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


safe_run(main, "Align", DESCRIPTIONS)
