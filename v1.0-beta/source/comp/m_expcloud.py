

import struct

DESCRIPTIONS = {
    "cloud": "Point cloud(s) (List Access, GeometryBase).",
    "classes": (
        "LAS class per point, e.g. from the import or the\n"
        "Ground Filter (optional, List Access)."),
    "origin": (
        "Coordinates added back to every point, e.g. the\n"
        "'shift' of an import, so the file is in LV95.\n"
        "Values in m."),
    "fmt": (
        "0 = .las, 1 = .laz (default), 2 = .xyz, 3 = .ply,\n"
        "4 = .copc.laz (cloud optimised: streams in Potree,\n"
        "QGIS and the Swiss LiDAR Viewer)"),
    "folder": "Target folder.",
    "name": "File name without extension (default cloud).",
    "export": "Connect a Button. Pressing it writes the file.",
    "path": "Path of the written file.",
    "count": "Number of points written.",
}
OUTPUT_NAMES = ["path", "count", "info"]


def rgb_of(colors):
    if colors is None:
        return None
    v = np.array([c.ToArgb() for c in colors], dtype=np.int64)
    return np.stack([(v >> 16) & 255, (v >> 8) & 255, v & 255], 1)


def write_las(path, xyz, rgb, cls):
    import laspy
    fmt = 3 if rgb is not None else 1
    h = laspy.LasHeader(point_format=fmt, version="1.2")
    h.offsets = np.floor(xyz.min(0))
    h.scales = np.array([0.001, 0.001, 0.001])
    las = laspy.LasData(h)
    las.x, las.y, las.z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    if rgb is not None:
        las.red, las.green, las.blue = (rgb[:, k] * 257
                                        for k in range(3))
    if cls is not None:
        las.classification = cls.astype(np.uint8)
    las.write(path)


def write_ply(path, xyz, rgb):
    n = xyz.shape[0]
    head = ["ply", "format binary_little_endian 1.0",
            "element vertex {}".format(n), "property double x",
            "property double y", "property double z"]
    dt = [("x", "<f8"), ("y", "<f8"), ("z", "<f8")]
    if rgb is not None:
        head += ["property uchar red", "property uchar green",
                 "property uchar blue"]
        dt += [("r", "u1"), ("g", "u1"), ("b", "u1")]
    head.append("end_header")
    rec = np.zeros(n, dtype=dt)
    rec["x"], rec["y"], rec["z"] = xyz.T
    if rgb is not None:
        rec["r"], rec["g"], rec["b"] = rgb.T
    with open(path, "wb") as fh:
        fh.write(("\n".join(head) + "\n").encode("ascii"))
        fh.write(rec.tobytes())


# ================================================= COPC writer
LV95_WKT = (
    'PROJCS["CH1903+ / LV95",GEOGCS["CH1903+",DATUM["CH1903+",'
    'SPHEROID["Bessel 1841",6377397.155,299.1528128],'
    'TOWGS84[674.374,15.056,405.346,0,0,0,0]],'
    'PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]],'
    'PROJECTION["Hotine_Oblique_Mercator_Azimuth_Center"],'
    'PARAMETER["latitude_of_center",46.9524055555556],'
    'PARAMETER["longitude_of_center",7.43958333333333],'
    'PARAMETER["azimuth",90],'
    'PARAMETER["rectified_grid_angle",90],'
    'PARAMETER["scale_factor",1],'
    'PARAMETER["false_easting",2600000],'
    'PARAMETER["false_northing",1200000],'
    'UNIT["metre",1],AUTHORITY["EPSG","2056"]]')


def copc_nodes(xyz, node_max=20000):
    """Octree order for COPC: list of ((level, x, y, z), idx)."""
    lo, hi = xyz.min(0), xyz.max(0)
    cen = (lo + hi) / 2.0
    half = max(float((hi - lo).max()) / 2.0, 1e-3) * 1.0001
    mn = cen - half
    rem = np.random.default_rng(1).permutation(xyz.shape[0])
    nodes = []
    for L in range(13):
        if rem.size == 0:
            break
        g = 128 * 2 ** L
        cell = np.floor((xyz[rem] - mn) / (2 * half / g))
        cell = np.clip(cell, 0, g - 1).astype(np.int64)
        nk = cell // 128
        nkey = (nk[:, 0] * (2 ** L) + nk[:, 1]) * (2 ** L) + nk[:, 2]
        if L == 12:
            take = np.ones(rem.size, dtype=bool)
        else:
            key = (cell[:, 0] * g + cell[:, 1]) * g + cell[:, 2]
            _, first = np.unique(key, return_index=True)
            take = np.zeros(rem.size, dtype=bool)
            take[first] = True
            # small nodes keep all their points
            u, inv, cnt = np.unique(nkey, return_inverse=True,
                                    return_counts=True)
            left = np.bincount(inv.ravel(), weights=~take,
                               minlength=u.size)
            small = (left < node_max // 4)[inv.ravel()]
            take |= small
        sel, sk = rem[take], nkey[take]
        snk = nk[take]
        order = np.argsort(sk, kind="stable")
        sel, sk, snk = sel[order], sk[order], snk[order]
        cut = np.flatnonzero(np.diff(sk)) + 1
        for a, b in zip(np.r_[0, cut], np.r_[cut, sk.size]):
            x, y, z = (int(v) for v in snk[a])
            nodes.append(((L, x, y, z), sel[a:b]))
        rem = rem[~take]
    return nodes, cen, half


def write_copc(path, xyz, rgb, cls):
    import lazrs
    n = xyz.shape[0]
    pf = 7 if rgb is not None else 6
    rl = 36 if pf == 7 else 30
    scale = 0.001
    off = np.floor(xyz.min(0))
    nodes, cen, half = copc_nodes(xyz)
    rec = np.zeros(n, dtype=[
        ("X", "<i4"), ("Y", "<i4"), ("Z", "<i4"), ("I", "<u2"),
        ("ret", "u1"), ("flags", "u1"), ("cls", "u1"),
        ("ud", "u1"), ("ang", "<i2"), ("psid", "<u2"),
        ("t", "<f8")] + ([("R", "<u2"), ("G", "<u2"),
                          ("B", "<u2")] if pf == 7 else []))
    q = np.rint((xyz - off) / scale).astype(np.int64)
    rec["X"], rec["Y"], rec["Z"] = q[:, 0], q[:, 1], q[:, 2]
    rec["ret"] = 0x11
    if cls is not None:
        rec["cls"] = np.clip(cls, 0, 255)
    if pf == 7:
        rec["R"], rec["G"], rec["B"] = (rgb[:, k] * 257
                                        for k in range(3))
    laz = lazrs.LazVlr.new_for_compression(pf, 0, True)
    lazdata = bytes(laz.record_data())
    lv95 = 2.4e6 < cen[0] < 2.9e6 and 1.0e6 < cen[1] < 1.4e6

    def vlr(uid, rid, data, desc=""):
        return struct.pack("<H16sHH32s", 0, uid.encode(), rid,
                           len(data), desc.encode()) + data
    info_len = 160
    vlrs_wo = [vlr("laszip encoded", 22204, lazdata,
                   "lazrs")]
    if lv95:
        vlrs_wo.append(vlr("LASF_Projection", 2112,
                           LV95_WKT.encode() + b"\0", "WKT"))
    vsize = 54 + info_len + sum(len(v) for v in vlrs_wo)
    start = 375 + vsize
    lo = xyz.min(0)
    hi = xyz.max(0)
    with open(path, "w+b") as fh:
        fh.write(bytes(start))
        comp = lazrs.LasZipCompressor(fh, laz)
        comp.reserve_offset_to_chunk_table()
        entries = []
        for key, idx in nodes:
            o = fh.tell()
            comp.compress_many(rec[idx].tobytes())
            comp.finish_current_chunk()
            entries.append((key, o, fh.tell() - o, idx.size))
        comp.done()
        fh.seek(0, 2)
        evlr_at = fh.tell()
        page = b"".join(struct.pack("<4iQii", *k, o, s, c)
                        for k, o, s, c in entries)
        fh.write(struct.pack("<H16sHQ32s", 0, b"copc", 1000,
                             len(page), b"EPT hierarchy"))
        hier_at = fh.tell()
        fh.write(page)
        info = struct.pack("<5d2Q2d11Q", cen[0], cen[1], cen[2],
                           half, 2 * half / 128, hier_at,
                           len(page), 0.0, 0.0, *([0] * 11))
        rets = [n] + [0] * 14
        head = struct.pack(
            "<4sHH16sBB32s32sHHHIIBHI5I3d3d6dQQIQ15Q",
            b"LASF", 0, 16 if lv95 else 0, bytes(16), 1, 4,
            b"MURMELI", b"MURMELI 1.0 COPC", 1, 2026, 375,
            start, 1 + len(vlrs_wo), pf | 0x80, rl, 0,
            0, 0, 0, 0, 0, scale, scale, scale,
            off[0], off[1], off[2], hi[0], lo[0], hi[1], lo[1],
            hi[2], lo[2], 0, evlr_at, 1, n, *rets)
        assert len(head) == 375
        fh.seek(0)
        fh.write(head)
        fh.write(vlr("copc", 1, info, "copc info"))
        for v in vlrs_wo:
            fh.write(v)
    return len(nodes)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    xyz, colors = load_cloud("cloud")
    if xyz is None:
        remark("Connect a point cloud to 'cloud'.")
        out["info"] = "Connect a point cloud."
        return out
    s = m_per_unit()
    pts = xyz * s
    org = load_points("origin")
    if org:
        pts = pts + np.array([org[0].X, org[0].Y, org[0].Z])
    cls = None
    raw = get_list("classes")
    if raw:
        if len(raw) == xyz.shape[0]:
            cls = np.array([int(v) for v in raw])
        else:
            warn("'classes' has {} values for {} points; ignored."
                 .format(len(raw), xyz.shape[0]))
    fmt = min(max(get_opt("fmt", 1, int), 0), 4)
    ext = [".las", ".laz", ".xyz", ".ply", ".copc.laz"][fmt]
    out["count"] = int(xyz.shape[0])
    if not get_opt("export", False, bool):
        out["info"] = "{:,} points, press 'export' to write {}" \
            .format(xyz.shape[0], ext)
        return out
    folder = str(globals().get("folder") or "").strip()
    if not folder or not os.path.isdir(folder):
        error("Set 'folder' to an existing folder.")
        return out
    name = str(globals().get("name") or "cloud").strip()
    path = os.path.join(folder, name + ext)
    rgb = rgb_of(colors)
    extra = ""
    if fmt in (0, 1):
        write_las(path, pts, rgb, cls)
    elif fmt == 4:
        k = write_copc(path, pts, rgb, cls)
        extra = ", {} octree nodes".format(k)
    elif fmt == 2:
        cols = pts if rgb is None else np.hstack([pts, rgb])
        np.savetxt(path, cols, fmt=["%.3f"] * 3 +
                   (["%d"] * 3 if rgb is not None else []))
    else:
        write_ply(path, pts, rgb)
    out["path"] = path
    out["info"] = "{:,} points written to {}{}".format(
        xyz.shape[0], path, extra)
    return out


safe_run(main, "Export Cloud", DESCRIPTIONS)
