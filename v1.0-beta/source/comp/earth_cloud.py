
# ================================================ point clouds
# A cloud is worked through a surface: a raster of its ground.
# The tools change the surface, every point moves up or down with
# the ground under it, so trees and houses go along and the cloud
# keeps its points, their order and colours.

SURFACE_POINTS = 4000000         # enough for the surface
SURFACE_CELLS = 1000000
SHOWN_POINTS = 1500000           # while working


class CloudGround(object):
    """The ground of a cloud as a mesh, and for every point the
    four corners it moves with."""

    def __init__(self, xyz, cell, objects, unit):
        n = xyz.shape[0]
        k = max(1, int(math.ceil(n / float(SURFACE_POINTS))))
        p = xyz[::k]
        lo = xyz.min(0)
        w = np.maximum(np.ptp(xyz[:, :2], axis=0), 1e-9)
        fine = 1.5 * math.sqrt(w[0] * w[1] / p.shape[0])
        cell = max(cell if cell > 0 else fine,
                   math.sqrt(w[0] * w[1] / SURFACE_CELLS), 1e-9)
        if objects:
            g = ground_filter(p, 0.0, 40.0 / unit, 0.15,
                              0.3 / unit)
            if g.sum() > 0.05 * len(p):
                p = p[g]
        nx, ny = (np.floor(w / cell).astype(np.int64) + 1)
        i = np.minimum(((p[:, 0] - lo[0]) / cell).astype(
            np.int64), nx - 1)
        j = np.minimum(((p[:, 1] - lo[1]) / cell).astype(
            np.int64), ny - 1)
        c = j * nx + i
        cnt = np.bincount(c, minlength=nx * ny).reshape(ny, nx)
        z = np.bincount(c, p[:, 2] - lo[2], nx * ny).reshape(
            ny, nx) / np.maximum(cnt, 1)
        ok = cnt > 0
        # where the cloud has any point (under trees too) and in
        # small gaps the ground goes on
        q = xyz[::k]
        a = np.zeros((ny, nx), bool)
        a[np.minimum(((q[:, 1] - lo[1]) / cell).astype(np.int64),
                     ny - 1),
          np.minimum(((q[:, 0] - lo[0]) / cell).astype(np.int64),
                     nx - 1)] = True
        a = ndimage.binary_closing(np.pad(a, 3), iterations=3)[
            3:-3, 3:-3] | ok
        z = _fill_holes(np.where(ok, z, 0.0), ok)
        self.cell, self.lo, self.nx, self.ny = cell, lo, nx, ny
        self.vid = np.full((ny, nx), -1, np.int64)
        self.vid[a] = np.arange(int(a.sum()))
        jj, ii = np.nonzero(a)
        self.V = np.column_stack([lo[0] + (ii + 0.5) * cell,
                                  lo[1] + (jj + 0.5) * cell,
                                  z[a] + lo[2]])
        v = self.vid
        f = np.column_stack([v[:-1, :-1].ravel(),
                             v[:-1, 1:].ravel(),
                             v[1:, 1:].ravel(),
                             v[1:, :-1].ravel()])
        f = f[(f >= 0).all(1)]
        self.T = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        # cells without ground take the nearest one
        near = ndimage.distance_transform_edt(
            ~a, return_distances=False, return_indices=True)
        self.any = v[tuple(near)]

    def corners(self, xyz):
        """For every point: four vertices and their shares."""
        u = np.clip((xyz[:, 0] - self.lo[0]) / self.cell - 0.5,
                    0, max(self.nx - 1.000001, 0))
        w = np.clip((xyz[:, 1] - self.lo[1]) / self.cell - 0.5,
                    0, max(self.ny - 1.000001, 0))
        i, j = u.astype(np.int64), w.astype(np.int64)
        u, w = u - i, w - j
        i1 = np.minimum(i + 1, self.nx - 1)
        j1 = np.minimum(j + 1, self.ny - 1)
        a = self.any
        return (np.column_stack([a[j, i], a[j, i1], a[j1, i],
                                 a[j1, i1]]),
                np.column_stack([(1 - u) * (1 - w), u * (1 - w),
                                 (1 - u) * w, u * w]))

    def move(self, xyz, dz):
        """The cloud after the ground changed by dz."""
        out = xyz.copy()
        for s in range(0, len(xyz), 2000000):
            e = s + 2000000
            v, w = self.corners(xyz[s:e])
            out[s:e, 2] += (dz[v] * w).sum(1)
        return out


class CloudParts(object):
    """The points of a session, in the chunks of the surface."""

    def __init__(self, m, ground, xyz, colors):
        k = max(1, int(math.ceil(len(xyz)
                                 / float(SHOWN_POINTS))))
        pick = np.arange(0, len(xyz), k)
        v, w = ground.corners(xyz[pick])
        v = m.inv[v]
        first = v[np.arange(len(v)), w.argmax(1)]
        s, c = m.vc
        # a vertex outside every triangle has no chunk
        ch = np.where(s[first + 1] > s[first],
                      c[np.minimum(s[first], len(c) - 1)], 0)
        o = np.argsort(ch, kind="stable")
        self.at = np.searchsorted(ch[o], np.arange(m.nc + 1))
        self.xyz, self.v, self.w = xyz[pick[o]], v[o], w[o]
        self.col = [None] * m.nc
        if colors is not None and len(colors):
            for i in range(m.nc):
                q = pick[o[self.at[i]:self.at[i + 1]]]
                if q.size:
                    self.col[i] = subset_colors(colors, q)

    def points(self, m, i):
        """Points of chunk i as they are now."""
        s = slice(self.at[i], self.at[i + 1])
        p = self.xyz[s].copy()
        dz = m.P[:, 2]
        v = self.v[s]
        p[:, 2] += ((dz[v] - m.z0[v]) * self.w[s]).sum(1)
        return p
