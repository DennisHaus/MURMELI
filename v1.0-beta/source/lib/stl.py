

# ========================================================= STL

import struct


def write_stl(path, V, T, binary):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    n = n / np.where(ln > 0, ln, 1.0)[:, None]
    if binary:
        rec = np.zeros(T.shape[0], dtype=[
            ("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3),
            ("c", "<f4", 3), ("attr", "<u2")])
        rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
        with open(path, "wb") as fh:
            fh.write(b"MURMELI STL".ljust(80, b" "))
            fh.write(struct.pack("<I", T.shape[0]))
            fh.write(rec.tobytes())
    else:
        with open(path, "w") as fh:
            fh.write("solid murmeli\n")
            for k in range(T.shape[0]):
                fh.write(" facet normal {:e} {:e} {:e}\n".format(
                    *n[k]))
                fh.write("  outer loop\n")
                for p in (a[k], b[k], c[k]):
                    fh.write("   vertex {:e} {:e} {:e}\n".format(*p))
                fh.write("  endloop\n endfacet\n")
            fh.write("endsolid murmeli\n")


