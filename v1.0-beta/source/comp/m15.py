

DESCRIPTIONS = {
    "mesh": "Mesh(es) to convert (List Access).",
    "merge": (
        "True = merge coplanar faces into one (default).\n"
        "Fewer faces, faster booleans."),
    "brep": "Resulting Brep(s).",
    "solid": "True for every Brep that is a closed solid.",
}
OUTPUT_NAMES = ["brep", "solid", "info"]


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    ms = []
    for g in resolve(raw_items("mesh")):
        if isinstance(g, rg.Mesh):
            ms.append(g)
        else:
            ms += to_meshes(g, True)
    if not ms:
        remark("Connect a mesh to 'mesh'.")
        out["info"] = "Connect a mesh."
        return out
    big = sum(m.Faces.Count for m in ms)
    if big > 50000:
        warn("{:,} faces: the conversion can take a while and the "
             "Brep will be heavy. Reduce the mesh first."
             .format(big))
    breps, solid = [], []
    for m in ms:
        m = m.DuplicateMesh()
        m.Vertices.CombineIdentical(True, True)
        m.UnifyNormals()
        b = rg.Brep.CreateFromMesh(m, True)
        if b is None:
            warn("A mesh could not be converted.")
            continue
        if get_opt("merge", True, bool):
            try:
                b.MergeCoplanarFaces(tol())
            except Exception:
                pass
        if b.IsSolid and b.SolidOrientation == \
                rg.BrepSolidOrientation.Inward:
            b.Flip()
        breps.append(b)
        solid.append(bool(b.IsSolid))
    out["brep"] = breps
    out["solid"] = solid
    out["info"] = "{} Brep(s), {} solid, {:,} mesh faces".format(
        len(breps), sum(solid), big)
    return out


safe_run(main, "Mesh > Brep", DESCRIPTIONS)
