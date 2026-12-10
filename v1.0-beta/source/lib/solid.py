

# =================================================== solid blocks

def heightfield_solid(x0, y0, cell, ztop, zbot, mask):
    """Closed block over raster cells.

    ztop, zbot: node heights (ny+1, nx+1), or a number for flat.
    mask: cells (ny, nx) that belong to the block.
    -> verts (n, 3), quads (k, 4), outward, no unused vertices."""
    ny, nx = mask.shape
    nn = (ny + 1) * (nx + 1)
    X, Y = np.meshgrid(x0 + np.arange(nx + 1) * cell,
                       y0 + np.arange(ny + 1) * cell)
    zt = np.broadcast_to(np.asarray(ztop, float), X.shape)
    zb = np.broadcast_to(np.asarray(zbot, float), X.shape)
    V = np.vstack([
        np.column_stack([X.ravel(), Y.ravel(), zt.ravel()]),
        np.column_stack([X.ravel(), Y.ravel(), zb.ravel()])])
    node = np.arange(nn).reshape(ny + 1, nx + 1)
    j, i = np.nonzero(mask)
    a, b = node[j, i], node[j, i + 1]
    c, d = node[j + 1, i + 1], node[j + 1, i]
    F = [np.column_stack([a, b, c, d]),
         np.column_stack([a, d, c, b]) + nn]
    m = np.pad(mask, 1, constant_values=False)
    # walls along open cell edges (edge as on the top face)
    sides = [
        (~m[:-2, 1:-1], node[:-1, :-1], node[:-1, 1:]),   # south
        (~m[1:-1, 2:], node[:-1, 1:], node[1:, 1:]),      # east
        (~m[2:, 1:-1], node[1:, 1:], node[1:, :-1]),      # north
        (~m[1:-1, :-2], node[1:, :-1], node[:-1, :-1]),   # west
    ]
    for open_, p, q in sides:
        sel = mask & open_
        p, q = p[sel], q[sel]
        F.append(np.column_stack([q, p, p + nn, q + nn]))
    F = np.vstack(F)
    used = np.unique(F)
    remap = np.full(V.shape[0], -1, dtype=np.int64)
    remap[used] = np.arange(used.size)
    return V[used], remap[F]


def solid_check(V, F):
    """(closed, volume) of a quad mesh."""
    tri = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    fwd = {tuple(x) for x in e.tolist()}
    closed = all((b, a) in fwd for a, b in fwd) and \
        len(fwd) == e.shape[0]
    a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    vol = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6
    return closed, vol
