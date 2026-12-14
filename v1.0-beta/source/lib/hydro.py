# ====================================================== hydrology

OFFS = [(-1, -1), (-1, 0), (-1, 1), (0, -1),
        (0, 1), (1, -1), (1, 0), (1, 1)]


def flow_routing(zz, cell, verbose=False):
    """Priority-flood depression filling + D8 flow directions.

    Returns filled heights, receiver index per cell (-1 = outlet)
    and the processing order (every receiver comes before its
    donors)."""
    ny, nx = zz.shape
    n = ny * nx
    valid = ~np.isnan(zz)
    p = np.pad(valid, 1, constant_values=False)
    inner = np.ones_like(valid)
    for dj, di in OFFS:
        inner &= p[1 + dj:ny + 1 + dj, 1 + di:nx + 1 + di]
    seed = valid & ~inner

    zl = np.where(valid, zz, np.inf).ravel().tolist()
    vl = valid.ravel().tolist()
    # tie-break on flat ground: the lower line of the terrain
    # seen at a larger scale (the valley centre) drains first,
    # so water on a flat valley floor runs down its middle
    zf = np.where(valid, zz, np.nanmean(zz) if valid.any() else 0)
    sm = ndimage.gaussian_filter(zf, 4.0, mode="nearest")
    sm = sm.ravel().tolist()
    filled = list(zl)
    recv = [-1] * n
    seen = bytearray(n)
    heap = []
    for c in np.flatnonzero(seed).tolist():
        heap.append((zl[c], sm[c], c))
        seen[c] = 1
    heapq.heapify(heap)
    order = []
    push, pop = heapq.heappush, heapq.heappop
    n_done = 0
    while heap:
        fz, _s, c = pop(heap)
        order.append(c)
        n_done += 1
        if verbose and n_done % 100000 == 0:
            show_progress(0.15 + 0.45 * n_done / float(n),
                          "water routing")
        j, i = divmod(c, nx)
        for dj, di in OFFS:
            jj = j + dj
            ii = i + di
            if jj < 0 or jj >= ny or ii < 0 or ii >= nx:
                continue
            nb = jj * nx + ii
            if seen[nb] or not vl[nb]:
                continue
            seen[nb] = 1
            z2 = zl[nb]
            if z2 < fz:
                z2 = fz
            filled[nb] = z2
            recv[nb] = c
            push(heap, (z2, sm[nb], nb))

    filled = np.array(filled).reshape(ny, nx)
    filled[~valid] = np.nan
    recv = np.array(recv, dtype=np.int64).reshape(ny, nx)

    # steepest descent wherever it keeps the order consistent
    idx = np.arange(n).reshape(ny, nx)
    pz = np.pad(zz, 1, constant_values=np.nan)
    pf = np.pad(filled, 1, constant_values=np.nan)
    pi = np.pad(idx, 1, constant_values=-1)
    best = np.zeros((ny, nx))
    best_i = np.full((ny, nx), -1, dtype=np.int64)
    with np.errstate(invalid="ignore"):
        for dj, di in OFFS:
            sl = (slice(1 + dj, ny + 1 + dj),
                  slice(1 + di, nx + 1 + di))
            drop = (zz - pz[sl]) / (cell * math.hypot(dj, di))
            ok = (drop > best) & (pf[sl] < filled)
            best = np.where(ok, drop, best)
            best_i = np.where(ok, pi[sl], best_i)
        dry = (filled - zz) <= 1e-9
    use = (best_i >= 0) & dry
    recv[use] = best_i[use]
    return filled, recv.ravel(), order


def accumulate(recv, order, weight):
    """Upstream sum of 'weight' (e.g. cell area)."""
    acc = np.nan_to_num(weight).ravel().astype(float).tolist()
    rl = recv.tolist()
    for c in reversed(order):
        r = rl[c]
        if r >= 0:
            acc[r] += acc[c]
    return np.array(acc)


def label_regions(mask):
    """8-connected components of a boolean grid (0 = none)."""
    ny, nx = mask.shape
    ml = mask.ravel().tolist()
    lab = [0] * (ny * nx)
    cur = 0
    for s in np.flatnonzero(mask).tolist():
        if lab[s]:
            continue
        cur += 1
        lab[s] = cur
        stack = [s]
        while stack:
            c = stack.pop()
            j, i = divmod(c, nx)
            for dj, di in OFFS:
                jj = j + dj
                ii = i + di
                if 0 <= jj < ny and 0 <= ii < nx:
                    nb = jj * nx + ii
                    if ml[nb] and not lab[nb]:
                        lab[nb] = cur
                        stack.append(nb)
    return np.array(lab).reshape(ny, nx), cur


def trace(recv, start, stop=None):
    """Cell path downstream from 'start'."""
    rl = recv
    path = [start]
    seen = {start}
    c = start
    while True:
        r = int(rl[c])
        if r < 0 or r in seen:
            break
        path.append(r)
        if stop is not None and stop(r):
            break
        seen.add(r)
        c = r
    return path


def path_curve(g, cells, zsurf, start_pt=None, smooth=False):
    nx = g.nx
    pts = []
    if start_pt is not None:
        pts.append(start_pt)
    for c in cells:
        j, i = divmod(int(c), nx)
        z = zsurf[j, i]
        if math.isnan(z):
            continue
        pts.append(rg.Point3d(float(g.xs[i]), float(g.ys[j]),
                              float(z)))
    if len(pts) < 2:
        return None
    if smooth and len(pts) > 3:
        return rg.Curve.CreateControlPointCurve(pts, 3)
    return rg.PolylineCurve(pts)


def snap_outlet(g, acc, x, y, radius):
    """Cell with the largest flow accumulation near (x, y)."""
    j, i = g.index_of(x, y)
    r = max(0, int(math.ceil(radius / g.cell)))
    best, best_c = -1.0, None
    for jj in range(j - r, j + r + 1):
        for ii in range(i - r, i + r + 1):
            if not g.inside(jj, ii):
                continue
            dx = (ii - i) * g.cell
            dy = (jj - j) * g.cell
            if math.hypot(dx, dy) > radius + 1e-9 and r > 0:
                continue
            c = jj * g.nx + ii
            a = acc[c]
            if a > best:
                best, best_c = a, c
    return best_c


def basin_solid(g, mask, zz, level):
    """Closed mesh of the water body: flat top, terrain bottom."""
    zc = corner_heights(zz)
    x0 = g.xs[0] - g.cell / 2.0
    y0 = g.ys[0] - g.cell / 2.0
    verts = []
    top_i = {}
    bot_i = {}

    def vid(cj, ci, top):
        d = top_i if top else bot_i
        k = (cj, ci)
        if k not in d:
            z = level
            if not top:
                zb = zc[cj, ci]
                z = level if math.isnan(zb) else min(zb, level)
            d[k] = len(verts)
            verts.append((x0 + ci * g.cell, y0 + cj * g.cell, z))
        return d[k]

    faces = []
    ny, nx = mask.shape
    for j, i in np.argwhere(mask).tolist():
        c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
        t = [vid(a, b, True) for a, b in c]
        bt = [vid(a, b, False) for a, b in c]
        faces.append(t)
        faces.append(bt[::-1])
        sides = [((j - 1, i), c[0], c[1]),
                 ((j, i + 1), c[1], c[2]),
                 ((j + 1, i), c[2], c[3]),
                 ((j, i - 1), c[3], c[0])]
        for (nj, ni), a, b in sides:
            inside = 0 <= nj < ny and 0 <= ni < nx \
                and mask[nj, ni]
            if not inside:
                faces.append([vid(a[0], a[1], False),
                              vid(b[0], b[1], False),
                              vid(b[0], b[1], True),
                              vid(a[0], a[1], True)])
    m = build_mesh_rgb(np.array(verts), np.array(faces))
    try:
        m.Vertices.CombineIdentical(True, True)
        m.Faces.CullDegenerateFaces()
        m.UnifyNormals()
        if m.IsClosed and m.Volume() < 0:
            m.Flip(True, True, True)
        m.Normals.ComputeNormals()
    except Exception:
        pass
    return m





# ===================================== multiple flow directions

def mfd_accumulate(filled, recv, order, weight, cell, p=1.1):
    """Upstream area with multiple flow directions (Freeman).

    Each cell passes its water to all lower neighbours, in
    proportion to slope^p; on flats it follows the single
    receiver of the priority flood. Gives smooth, branching
    patterns instead of the straight lines of D8."""
    ny, nx = filled.shape
    n = ny * nx
    valid = ~np.isnan(filled)
    fz = np.where(valid, filled, np.inf)
    idx = np.arange(n).reshape(ny, nx)
    pz = np.pad(fz, 1, constant_values=np.inf)
    pi = np.pad(idx, 1, constant_values=-1)
    src, dst, val = [], [], []
    tot = np.zeros((ny, nx))
    parts = []
    rr = recv.reshape(ny, nx)
    passes = valid & (rr >= 0)      # outlets keep their water
    for dj, di in OFFS:
        sl = (slice(1 + dj, ny + 1 + dj),
              slice(1 + di, nx + 1 + di))
        with np.errstate(invalid="ignore"):
            drop = (fz - pz[sl]) / (cell * math.hypot(dj, di))
        ok = passes & np.isfinite(pz[sl]) & (drop > 1e-12)
        wgt = np.where(ok, np.power(np.where(ok, drop, 0.0), p),
                       0.0)
        tot += wgt
        parts.append((ok, wgt, pi[sl]))
    for ok, wgt, nb in parts:
        c = idx[ok]
        src.append(c)
        dst.append(nb[ok])
        val.append(wgt[ok] / tot[ok])
    # flats: single receiver
    flat = passes & (tot <= 0)
    fl = flat
    src.append(idx[fl])
    dst.append(rr[fl])
    val.append(np.ones(int(fl.sum())))
    src = np.concatenate(src)
    dst = np.concatenate(dst)
    val = np.concatenate(val)
    w = np.nan_to_num(weight).ravel().astype(float)
    # order: donors first (reverse priority-flood order)
    pos = np.full(n, -1, dtype=np.int64)
    ordr = np.asarray(order, dtype=np.int64)[::-1]
    pos[ordr] = np.arange(ordr.size)
    rest = np.flatnonzero(pos < 0)
    pos[rest] = ordr.size + np.arange(rest.size)
    from scipy import sparse
    A = sparse.csr_matrix(
        (np.concatenate([np.ones(n), -val]),
         (np.concatenate([pos, pos[dst]]),
          np.concatenate([pos, pos[src]]))), shape=(n, n))
    b = np.zeros(n)
    b[pos] = w
    try:
        from scipy.sparse.linalg import spsolve_triangular
        x = spsolve_triangular(A, b, lower=True)
    except Exception:
        return accumulate(recv, order, weight)
    return x[pos]


# ============================================== smooth outlines

# marching squares: corner bits a=1 (r,c), b=2 (r,c+1),
# c=4 (r+1,c+1), d=8 (r+1,c); sides 0 bottom, 1 right,
# 2 top, 3 left
_MS = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)],
       6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)],
       11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)],
       5: [(3, 0), (1, 2)], 10: [(0, 1), (2, 3)]}


def iso_lines(F, level):
    """Contour lines of grid F at 'level' (NaN = below).

    -> list of (k, 2) arrays in index coordinates (row, col);
    closed lines repeat their first point."""
    G = np.where(np.isnan(F), -np.inf, F)
    ny, nx = G.shape
    up = G > level
    a = up[:-1, :-1]
    b = up[:-1, 1:]
    c = up[1:, 1:]
    d = up[1:, :-1]
    case = (a * 1 + b * 2 + c * 4 + d * 8).astype(np.int64)
    rs, cs = np.nonzero((case > 0) & (case < 15))

    def side_pt(r, cc, s):
        if s == 0:
            v0, v1, p0, p1 = G[r, cc], G[r, cc + 1], (r, cc), \
                (r, cc + 1)
        elif s == 1:
            v0, v1, p0, p1 = G[r, cc + 1], G[r + 1, cc + 1], \
                (r, cc + 1), (r + 1, cc + 1)
        elif s == 2:
            v0, v1, p0, p1 = G[r + 1, cc], G[r + 1, cc + 1], \
                (r + 1, cc), (r + 1, cc + 1)
        else:
            v0, v1, p0, p1 = G[r, cc], G[r + 1, cc], (r, cc), \
                (r + 1, cc)
        if not np.isfinite(v0) or not np.isfinite(v1) or \
                v0 == v1:
            t = 0.5
        else:
            t = min(1.0, max(0.0, (level - v0) / (v1 - v0)))
        return (p0[0] + t * (p1[0] - p0[0]),
                p0[1] + t * (p1[1] - p0[1]))

    def side_key(r, cc, s):
        if s == 0:
            return ("h", r, cc)
        if s == 2:
            return ("h", r + 1, cc)
        if s == 3:
            return ("v", r, cc)
        return ("v", r, cc + 1)

    nbr = {}
    pts = {}
    for r, cc in zip(rs.tolist(), cs.tolist()):
        k = int(case[r, cc])
        segs = _MS[k]
        if k in (5, 10):
            centre = (G[r, cc] + G[r, cc + 1] + G[r + 1, cc + 1]
                      + G[r + 1, cc]) / 4.0
            if np.isfinite(centre) and centre > level:
                segs = [(3, 2), (1, 0)] if k == 5 else \
                    [(0, 3), (2, 1)]
        for s0, s1 in segs:
            k0 = side_key(r, cc, s0)
            k1 = side_key(r, cc, s1)
            if k0 not in pts:
                pts[k0] = side_pt(r, cc, s0)
            if k1 not in pts:
                pts[k1] = side_pt(r, cc, s1)
            nbr.setdefault(k0, []).append(k1)
            nbr.setdefault(k1, []).append(k0)
    lines = []
    used = set()
    # open chains start at ends with one neighbour
    starts = [k for k, v in nbr.items() if len(v) == 1]
    for s in starts + list(nbr.keys()):
        if s in used:
            continue
        chain = [s]
        used.add(s)
        cur = s
        while True:
            nxt = [q for q in nbr[cur] if q not in used]
            if not nxt:
                if len(chain) > 2 and chain[0] in nbr[cur]:
                    chain.append(chain[0])
                break
            cur = nxt[0]
            used.add(cur)
            chain.append(cur)
        if len(chain) >= 2:
            lines.append(np.array([pts[q] for q in chain]))
    return lines


def chaikin_xy(P, n, closed):
    """Corner cutting on an (k, d) array."""
    for _ in range(n):
        if P.shape[0] < 3:
            break
        if closed:
            Q = P[:-1]
            R = np.roll(Q, -1, axis=0)
            new = np.empty((2 * Q.shape[0], P.shape[1]))
            new[0::2] = 0.75 * Q + 0.25 * R
            new[1::2] = 0.25 * Q + 0.75 * R
            P = np.vstack([new, new[:1]])
        else:
            Q = 0.75 * P[:-1] + 0.25 * P[1:]
            R = 0.25 * P[:-1] + 0.75 * P[1:]
            mid = np.empty((2 * Q.shape[0], P.shape[1]))
            mid[0::2] = Q
            mid[1::2] = R
            P = np.vstack([P[:1], mid[1:-1], P[-1:]])
    return P
