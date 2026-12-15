

DESCRIPTIONS = dict(IMPORT_DESCRIPTIONS)
DESCRIPTIONS.update(ORTHO_DESCRIPTIONS)
LAS_DESC = {
    "shift": (
        "Suggested origin: the lower left kilometre corner\n"
        "of the data, in file coordinates. Not applied here;\n"
        "connect it to 'origin' (also of other imports) to\n"
        "move everything near 0/0/0."),
    "split": (
        "True = one cloud per file, in the order of 'path'\n"
        "(e.g. one per survey date for the Space-Time\n"
        "Stack). False = all files in one cloud (default)."),
    "field": (
        "Name of a LAS dimension read for every point, e.g.\n"
        "an extra dimension 'date' or 'days', or\n"
        "'intensity'. Empty = none."),
    "values": (
        "Value of 'field' for every point; with 'split' one\n"
        "branch per file."),
    "times": (
        "One time per file, for 'times' of the Space-Time\n"
        "Stack: the mean of 'field' if it is set (YYYYMMDD\n"
        "becomes a date), otherwise the date in the file\n"
        "name, e.g. 2025-06-02."),
}
OUTPUT_NAMES = ["cloud", "classes", "shift", "values", "times",
                "info"]


def name_date(path):
    """Date YYYYMMDD in a file name -> '2025-06-02' or None."""
    import re
    b = os.path.basename(path)
    pat = r"(?<!\d)(20\d\d)(\d\d)(\d\d)(?!\d)"
    for m in re.finditer(pat, b):
        y, mo, d = (int(g) for g in m.groups())
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return "{:04d}-{:02d}-{:02d}".format(y, mo, d)
    return None


def as_time(v):
    """A number like 20250602 (YYYYMMDD) -> '2025-06-02', so
    that months of different length count right; else v."""
    if v.is_integer() and 19000101 <= v <= 21001231:
        y, md = divmod(int(v), 10000)
        mo, d = divmod(md, 100)
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return "{:04d}-{:02d}-{:02d}".format(y, mo, d)
    return v


def tree_of_lists(lists):
    """List of lists -> DataTree, one branch per list."""
    from Grasshopper.Kernel.Data import GH_Path
    t = gh.DataTree[System.Object]()
    for k, items in enumerate(lists):
        path = GH_Path(k)
        t.EnsurePath(path)
        for it in items:
            t.Add(it, path)
    return t


def is_copc(path, laspy):
    if ".copc." in os.path.basename(path).lower():
        return True
    try:
        with laspy.CopcReader.open(path):
            return True
    except Exception:
        return False


def read_copc(path, laspy, pct):
    """Read only the levels needed for 'pct' of the points."""
    with laspy.CopcReader.open(path) as rd:
        hd = rd.header
        n = max(1, int(hd.point_count))
        w = max(float(hd.maxs[0] - hd.mins[0]), 1.0)
        d = max(float(hd.maxs[1] - hd.mins[1]), 1.0)
        if pct >= 100:
            return rd.query()
        spacing = math.sqrt(w * d / max(1.0, n * pct / 100.0))
        return rd.query(resolution=spacing)


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    files = file_list("path")
    if not files:
        remark("Connect one or more .las/.laz (or .xyz) files to "
               "'path'.")
        out["info"] = "Connect a file."
        return out
    try:
        import laspy
    except Exception as e:
        error("laspy could not be loaded: {}".format(e))
        out["info"] = "laspy missing."
        return out
    want = []
    for v in get_list("cls"):
        try:
            want.append(int(v))
        except Exception:
            pass
    pct = min(100.0, max(0.001, get_opt("pct", 0.1, float)))
    split = get_opt("split", False, bool)
    fld = str(get_opt("field", "", str) or "").strip()
    xyzs, cls_all, rgb, vals = [], [], [], []
    has_rgb = True
    kinds = []
    own, names = [], []

    def take(pts, dims, thin):
        nonlocal has_rgb
        c = np.asarray(pts.classification)
        sel = np.isin(c, want) if want else \
            np.ones(c.shape[0], dtype=bool)
        idx = np.flatnonzero(sel)
        if thin:
            idx = idx[keep_every(idx.size, pct)]
        if idx.size == 0:
            return
        xyzs.append(np.column_stack([
            np.asarray(pts.x)[idx], np.asarray(pts.y)[idx],
            np.asarray(pts.z)[idx]]))
        cls_all.append(c[idx])
        own.append(len(kinds))
        if fld:
            if fld in dims:
                v = np.asarray(pts[fld])[idx]
                vals.append(v.astype(np.float64))
            else:
                vals.append(np.full(idx.size, np.nan))
        col = {"red", "green", "blue"} <= dims
        has_rgb &= col
        if col:
            rgb.append(np.column_stack([
                np.asarray(pts.red)[idx],
                np.asarray(pts.green)[idx],
                np.asarray(pts.blue)[idx]]))

    n_text = 0
    for f in files:
        if not os.path.exists(f):
            warn("File not found: {}".format(f))
            continue
        kind = file_kind(f)
        if kind == "text":
            # x y z text (e.g. swissALTI3D .xyz): read it too, as
            # ground points (class 2)
            P = read_xyz_fast(f)
            if P.shape[0] == 0:
                warn("No points in {}".format(os.path.basename(f)))
                continue
            # a height grid is already sparse: all points are kept
            xyzs.append(P)
            cls_all.append(np.full(P.shape[0], 2, dtype=np.uint8))
            own.append(len(kinds))
            if fld:
                vals.append(np.full(P.shape[0], np.nan))
            has_rgb = False
            n_text += 1
            kinds.append("XYZ")
            names.append(f)
            continue
        if kind != "las":
            warn("{} is not a LAS/LAZ or x y z file.".format(
                os.path.basename(f)))
            continue
        if f.lower().endswith(".laz") and is_copc(f, laspy):
            try:
                pts = read_copc(f, laspy, pct)
                dims = set(pts.point_format.dimension_names)
                take(pts, dims, False)
                kinds.append("COPC")
                names.append(f)
                continue
            except Exception as e:
                warn("COPC read failed, reading the whole file: "
                     "{}".format(e))
        with laspy.open(f) as rd:
            dims = set(rd.header.point_format.dimension_names)
            n_all = max(int(rd.header.point_count), 1)
            n_rd = 0
            for pts in rd.chunk_iterator(2000000):
                n_rd += len(pts)
                stage(len(kinds), len(files), "file {} of {}".format(
                    len(kinds) + 1, len(files)), n_rd / float(n_all))
                take(pts, dims, True)
        kinds.append("LAZ" if f.lower().endswith(".laz")
                     else "LAS")
        names.append(f)
    if not xyzs:
        warn("No points read. Check the path and the classes.")
        out["info"] = "No points."
        return out
    if n_text:
        remark("{} x y z file(s) read as ground points, all points "
               "(a height grid). For a terrain mesh use Import "
               "XYZ.".format(n_text))
    xyz = np.vstack(xyzs)
    origin = get_origin(xyz[:, :2].min(0))
    colors, how = None, "no"
    want = globals().get("ortho")
    if isinstance(want, (list, tuple)):
        want = want[0] if want else None
    if want is None or bool(want):
        try:
            sc_rgb = sidecar_colors(files, xyz[:, 0], xyz[:, 1])
        except Exception as e:
            sc_rgb = None
            warn("Saved orthophotos not read: {}".format(e))
        if sc_rgb is not None:
            colors = rgb_colors(*sc_rgb)
            how = "SWISSIMAGE saved with the download"
    if colors is None and get_opt("ortho", False, bool):
        if in_switzerland(xyz[:, 0], xyz[:, 1]):
            try:
                ph = ortho_for(xyz[:, 0], xyz[:, 1],
                               max(0.05, get_opt("pixel", 0.25,
                                                 float)))
                colors = rgb_colors(*ph.colors_at(xyz[:, 0],
                                                  xyz[:, 1]))
                how = "SWISSIMAGE orthophoto, {:.2f} m".format(ph.px)
            except Exception as e:
                warn("Orthophoto failed: {}".format(e))
        else:
            warn("The points are not in LV95; no orthophoto.")
    if colors is None and has_rgb and rgb:
        c = np.vstack(rgb)
        colors = rgb_colors(c[:, 0], c[:, 1], c[:, 2])
        how = "from the file"
    # the cloud stays in the file's coordinates (e.g. LV95);
    # moved only when 'origin' is connected. 'shift' suggests
    # an origin (lower left kilometre corner) for later use.
    applied = bool(load_points("origin"))
    org_used = origin if applied else np.zeros(3)
    loc = to_model(xyz, org_used)
    cls = np.concatenate(cls_all).astype(int)
    val = np.concatenate(vals) if fld and vals else None
    if val is not None and np.isnan(val).all():
        warn("No dimension '{}' in the files; leave 'field' "
             "empty or check its name.".format(fld))
        val = None
    # chunk -> file: the points of file k, in reading order
    sizes = np.array([a.shape[0] for a in xyzs], dtype=np.int64)
    fid = np.repeat(np.asarray(own, dtype=np.int64), sizes)
    groups = [np.flatnonzero(fid == k) for k in range(len(kinds))]
    groups = [(names[k], g) for k, g in enumerate(groups)
              if g.size]
    if split:
        out["cloud"] = [make_cloud(loc[g], colors, g)
                        for _, g in groups]
        out["classes"] = tree_of_lists(
            [cls[g].tolist() for _, g in groups])
    else:
        out["cloud"] = make_cloud(loc, colors)
        out["classes"] = cls.tolist()
    out["shift"] = rg.Point3d(*origin.tolist())
    if val is not None:
        if split:
            out["values"] = tree_of_lists(
                [val[g].tolist() for _, g in groups])
        else:
            out["values"] = val.tolist()
    times = []
    for f, g in groups:
        if val is not None and np.isfinite(val[g]).any():
            times.append(as_time(float(np.nanmean(val[g]))))
        else:
            times.append(name_date(f))
    out["times"] = times if all(
        t is not None for t in times) else None
    if pct >= 5 and xyz.shape[0] > 20000000:
        warn("{:,} points: lower 'pct' if Rhino gets slow.".format(
            xyz.shape[0]))
    summary("{:,} points".format(xyz.shape[0]))
    out["info"] = "\n".join([
        "{} file(s) ({}), {:,} points ({})".format(
            len(files), ", ".join(sorted(set(kinds))),
            xyz.shape[0], "{:g} % of LAS/LAZ".format(pct) if
            n_text < len(kinds) else "all"),
        "classes: {}".format(sorted(set(cls.tolist()))),
        ("{} clouds, one per file".format(len(groups)) if split
         else "one cloud"),
        ("field '{}' read".format(fld) if val is not None
         else "no field read"),
        "colours: {}".format(how),
        ("moved by {:.0f} / {:.0f} ('origin')" if applied else
         "in file coordinates; suggested shift {:.0f} / {:.0f}")
        .format(origin[0], origin[1]),
        "time: {:.1f} s".format(time.time() - T0),
    ])
    return out


DESCRIPTIONS.update(LAS_DESC)
safe_run(main, "LAS/LAZ", DESCRIPTIONS)
