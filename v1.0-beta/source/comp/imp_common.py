

IMPORT_DESCRIPTIONS = {
    "path": "File path(s) (List Access, Type Hint str).",
    "origin": (
        "Point that is moved to 0/0/0 (in the file's\n"
        "coordinates, e.g. LV95). Connect the 'shift'\n"
        "output of another import here so that all data\n"
        "lines up. Empty = automatic (lowest corner,\n"
        "rounded down to whole kilometres)."),
    "pct": (
        "Share of points to keep in percent (default 0.1).\n"
        "A 1 km swissSURFACE3D tile has about 20 million\n"
        "points: 0.1 % = 20'000, 1 % = 200'000. Raise it\n"
        "step by step; 10 % and more can crash Rhino."),
    "cls": (
        "LAS classes to import (List Access, int), e.g. 2\n"
        "ground, 3-5 vegetation, 6 buildings, 9 water.\n"
        "Empty = all classes."),
    "cloud": "Imported point cloud (with RGB if available).",
    "classes": (
        "LAS class of every point (2 ground, 3-5 vegetation,\n"
        "6 buildings, 9 water)."),
    "shift": (
        "Origin that was moved to 0/0/0, in file\n"
        "coordinates. Connect to 'origin' of other imports."),
}


def file_list(name):
    out = []
    for v in get_list(name):
        s = str(v).strip().strip('"')
        if s:
            out.append(s)
    return out


def get_origin(default_xy):
    """Origin in file units: input point, or rounded corner."""
    pts = load_points("origin")
    if pts:
        return np.array([pts[0].X, pts[0].Y, pts[0].Z])
    x = math.floor(default_xy[0] / 1000.0) * 1000.0
    y = math.floor(default_xy[1] / 1000.0) * 1000.0
    return np.array([x, y, 0.0])


def to_model(xyz, origin):
    """File coordinates (m) -> local model units."""
    return (xyz - origin) / m_per_unit()


def keep_every(n, pct):
    if pct >= 100 or n == 0:
        return np.arange(n)
    step = max(1, int(round(100.0 / max(pct, 1e-6))))
    return np.arange(0, n, step)


def rgb_colors(r, g, b):
    """LAS colour channels (8 or 16 bit) -> .NET Color[]."""
    r, g, b = (np.asarray(c, dtype=np.float64) for c in (r, g, b))
    mx = max(r.max(initial=0), g.max(initial=0), b.max(initial=0))
    if mx > 255:
        r, g, b = r / 257.0, g / 257.0, b / 257.0
    c = np.stack([r, g, b], 1).clip(0, 255).astype(np.uint32)
    argb = np.uint32(0xFF000000) | (c[:, 0] << 16)
    argb = argb | (c[:, 1] << 8) | c[:, 2]
    vals = argb.view(np.int32).tolist()
    return System.Array[sd.Color]([sd.Color.FromArgb(v)
                                   for v in vals])


def read_xyz_fast(f):
    """Text file of x y z (space, comma, semicolon or tab), any
    header lines skipped. -> (n, 3)."""
    with open(f, "r", errors="ignore") as fh:
        txt = fh.read()
    txt = txt.replace(",", " ").replace(";", " ").replace("\t", " ")
    # drop leading lines that are not numbers (a header)
    k = 0
    while True:
        e = txt.find("\n", k)
        line = txt[k:] if e < 0 else txt[k:e]
        try:
            vals = [float(v) for v in line.split()]
            if len(vals) >= 3:
                break
        except ValueError:
            pass
        if e < 0:
            return np.zeros((0, 3))
        k = e + 1
    body = txt[k:]
    ncol = len(line.split())
    a = np.fromstring(body, sep=" ")
    if a.size % ncol:
        a = a[:a.size - a.size % ncol]
    return a.reshape(-1, ncol)[:, :3].astype(np.float64)


def file_kind(f):
    """'las' for LAS/LAZ (by signature), 'text' for x y z text,
    else 'other'."""
    try:
        with open(f, "rb") as fh:
            head = fh.read(64)
    except Exception:
        return "other"
    if head[:4] == b"LASF":
        return "las"
    try:
        head.decode("ascii")
        return "text"
    except Exception:
        return "other"
