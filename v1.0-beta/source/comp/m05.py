

DESCRIPTIONS = dict(IMPORT_DESCRIPTIONS)
DESCRIPTIONS.update({
    "join": "True = one joined mesh per file (default False).",
    "meshes": "Imported buildings as meshes.",
})
OUTPUT_NAMES = ["meshes", "shift", "info"]


def read_dxf(path):
    """Geometry of a DXF, read into a hidden document (m)."""
    tmp = Rhino.RhinoDoc.CreateHeadless(None)
    try:
        tmp.ModelUnitSystem = Rhino.UnitSystem.Meters
        if not tmp.Import(path):
            raise IOError("import failed")
        out = []
        for o in tmp.Objects:
            g = o.Geometry
            if g is None:
                continue
            out.append(g.Duplicate())
        return out
    finally:
        tmp.Dispose()


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    files = file_list("path")
    if not files:
        remark("Connect one or more .dxf files to 'path'.")
        out["info"] = "Connect a file."
        return out
    per_file = []
    for f in files:
        if not os.path.exists(f):
            warn("File not found: {}".format(f))
            continue
        try:
            geos = read_dxf(f)
        except Exception as e:
            warn("Could not read {}: {}".format(f, e))
            continue
        ms = []
        for g in geos:
            ms += to_meshes(g, False)
        per_file.append([m for m in ms if m and m.IsValid])
    meshes = [m for ms in per_file for m in ms]
    if not meshes:
        warn("No buildings found in the file(s).")
        out["info"] = "No geometry."
        return out
    bb = rg.BoundingBox.Empty
    for m in meshes:
        bb.Union(m.GetBoundingBox(True))
    origin = get_origin((bb.Min.X, bb.Min.Y))
    s = 1.0 / m_per_unit()
    xf = rg.Transform.Multiply(
        rg.Transform.Scale(rg.Point3d.Origin, s),
        rg.Transform.Translation(-origin[0], -origin[1],
                                 -origin[2]))
    res = []
    if get_opt("join", False, bool):
        for ms in per_file:
            j = join_meshes(ms)
            j.Transform(xf)
            res.append(j)
    else:
        for m in meshes:
            m.Transform(xf)
            res.append(m)
    out["meshes"] = res
    out["shift"] = rg.Point3d(*origin.tolist())
    out["info"] = "{} file(s), {} mesh(es), origin {:.0f} / " \
        "{:.0f}".format(len(per_file), len(res), origin[0],
                        origin[1])
    return out


safe_run(main, "DXF", DESCRIPTIONS)
