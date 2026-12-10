

DESCRIPTIONS = {
    "mesh": "Mesh(es) or Breps to orient (List Access).",
    "up": "False = make it face down (default), True = up.",
    "mesh_out": "Oriented mesh(es).",
    "flipped": "True for every mesh that was flipped.",
}
OUTPUT_NAMES = ["mesh_out", "flipped", "info"]


def upness(m):
    """Area-weighted mean of the normals' z, -1..1."""
    V, T = mesh_tris(m)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, c - a)
    total = np.linalg.norm(n, axis=1).sum()
    return float(n[:, 2].sum() / total) if total > 0 else 0.0


def main():
    out = dict.fromkeys(OUTPUT_NAMES)
    ms = []
    for g in resolve(raw_items("mesh")):
        ms += to_meshes(g, True)
    if not ms:
        remark("Connect a mesh to 'mesh'.")
        out["info"] = "Connect a mesh."
        return out
    want_up = get_opt("up", False, bool)
    res, flips = [], []
    for m in ms:
        m = m.DuplicateMesh()
        m.UnifyNormals()
        u = upness(m)
        flip = (u > 0) != want_up
        if flip:
            m.Flip(True, True, True)
        m.Normals.ComputeNormals()
        res.append(m)
        flips.append(bool(flip))
    out["mesh_out"] = res
    out["flipped"] = flips
    out["info"] = "{} mesh(es), {} flipped, now facing {}".format(
        len(res), sum(flips), "up" if want_up else "down")
    return out


safe_run(main, "Flipper", DESCRIPTIONS)
