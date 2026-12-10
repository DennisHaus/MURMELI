

DESCRIPTIONS = {
    "geo": "Meshes, Breps, SubDs to export (List Access).",
    "folder": "Target folder.",
    "name": "File name (default murmeli.stl).",
    "export": "Connect a Button. Pressing it writes the file.",
    "scale": (
        "Scale factor of the model, e.g. 0.001 for a model\n"
        "at 1:1000, 0.0005 for 1:2000 (default 1)."),
    "unit": (
        "Units in the file: 0 = millimetres (default, what\n"
        "printers expect), 1 = model units."),
    "binary": "True = binary STL (default), False = text.",
    "path": "Path of the written file.",
    "triangles": "Number of triangles written.",
}
OUTPUT_NAMES = ["path", "triangles", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    ms = []
    for g in resolve(raw_items("geo")):
        ms += to_meshes(g, True)
    if not ms:
        remark("Connect geometry to 'geo'.")
        out["info"] = "Connect geometry."
        return out
    V_all, T_all, off = [], [], 0
    for m in ms:
        V, T = mesh_tris(m)
        V_all.append(V)
        T_all.append(T + off)
        off += V.shape[0]
    V = np.vstack(V_all)
    T = np.vstack(T_all)
    f = get_opt("scale", 1.0, float) or 1.0
    if get_opt("unit", 0, int) == 0:
        f *= m_per_unit() * 1000.0
    V = V * f
    closed = all(m.IsClosed for m in ms)
    size = np.ptp(V, axis=0)
    info = "{:,} triangles, size {:.1f} x {:.1f} x {:.1f}{}".format(
        T.shape[0], size[0], size[1], size[2],
        " mm" if get_opt("unit", 0, int) == 0 else "")
    if not closed:
        warn("Not all meshes are closed; printers need closed "
             "solids (use Mesh Clipper with 'solid').")
    out["triangles"] = int(T.shape[0])
    if get_opt("export", False, bool):
        folder = str(globals().get("folder") or "").strip()
        name = str(globals().get("name") or "murmeli.stl").strip()
        if not name.lower().endswith(".stl"):
            name += ".stl"
        if not folder or not os.path.isdir(folder):
            error("Set 'folder' to an existing folder.")
            out["info"] = info
            return out
        path = os.path.join(folder, name)
        write_stl(path, V, T, get_opt("binary", True, bool))
        out["path"] = path
        info += "\nwritten: " + path
    else:
        info += "\npress 'export' to write the file"
    out["info"] = info
    return out


safe_run(main, "STL", DESCRIPTIONS)
