

# ================================================== registration

from scipy.spatial import cKDTree


def kabsch(P, Q, with_scale=False):
    """Best R, t, s with s * R @ p + t ~ q (P, Q: (n, 3))."""
    cp, cq = P.mean(0), Q.mean(0)
    A, B = P - cp, Q - cq
    U, S, Vt = np.linalg.svd(A.T @ B)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1.0, 1.0, d])
    R = Vt.T @ D @ U.T
    s = 1.0
    if with_scale:
        s = float(np.trace(np.diag(S) @ D) / max((A ** 2).sum(),
                                                  1e-18))
    t = cq - s * R @ cp
    return R, t, s


def to_matrix(R, t, s=1.0):
    M = np.eye(4)
    M[:3, :3] = s * R
    M[:3, 3] = t
    return M


def apply(M, P):
    return P @ M[:3, :3].T + M[:3, 3]


def normals_of(tgt, tree, k=12):
    """Unit normals by local plane fit (z up)."""
    _, nb = tree.query(tgt, k=min(k, tgt.shape[0]))
    P = tgt[nb] - tgt[nb].mean(1, keepdims=True)
    C = np.einsum("nki,nkj->nij", P, P)
    w, v = np.linalg.eigh(C)
    n = v[:, :, 0]
    n[n[:, 2] < 0] *= -1
    return n


def icp_refine(src, tree, tgt, M, iters=40, max_d=0.0, trim=0.8,
        nrm=None):
    """Trimmed point-to-plane ICP (rigid). -> M, rms, used."""
    if nrm is None:
        nrm = normals_of(tgt, tree)
    rms = float("inf")
    used = 0
    for _ in range(iters):
        P = apply(M, src)
        d, k = tree.query(P)
        keep = np.isfinite(d)
        if max_d > 0:
            keep &= d <= max_d
        if keep.sum() < 10:
            break
        keep &= d <= np.quantile(d[keep], trim)
        p, q, n = P[keep], tgt[k[keep]], nrm[k[keep]]
        A = np.column_stack([np.cross(p, n), n])
        b = ((q - p) * n).sum(1)
        x, *_ = np.linalg.lstsq(A, b, rcond=None)
        rx, ry, rz = x[:3]
        Rm = np.array([[1, -rz, ry], [rz, 1, -rx], [-ry, rx, 1]])
        U, _, Vt = np.linalg.svd(Rm)
        Rm = U @ Vt
        M = to_matrix(Rm, x[3:]) @ M
        new = float(np.sqrt((((q - p) * n).sum(1) ** 2).mean()))
        used = int(keep.sum())
        if abs(rms - new) < 1e-7 * max(1.0, new):
            rms = new
            break
        rms = new
    return M, rms, used


def coarse_search(src, tgt, steps=24, grid=9, n=2500):
    """Start pose: try rotations about z and positions over the
    target; score = vertical misfit against the target surface.
    Works when the scan covers only part of the target."""
    rng = np.random.RandomState(0)
    s = src[rng.choice(src.shape[0], min(n, src.shape[0]),
                       replace=False)]
    tree2 = cKDTree(tgt[:, :2])
    lo, hi = tgt[:, :2].min(0), tgt[:, :2].max(0)
    sc = s[:, :2] - (s[:, :2].min(0) + s[:, :2].max(0)) / 2
    best = []
    for k in range(steps):
        show_progress(k / float(steps), "searching the turn")
        a = 2 * math.pi * k / steps
        ca, sa = math.cos(a), math.sin(a)
        r = sc @ np.array([[ca, sa], [-sa, ca]])
        half = (r.max(0) - r.min(0)) / 2
        xs = np.linspace(lo[0] + half[0], hi[0] - half[0], grid) \
            if hi[0] - lo[0] > 2 * half[0] else [(lo[0] + hi[0]) / 2]
        ys = np.linspace(lo[1] + half[1], hi[1] - half[1], grid) \
            if hi[1] - lo[1] > 2 * half[1] else [(lo[1] + hi[1]) / 2]
        for cx in xs:
            for cy in ys:
                xy = r + (cx, cy)
                d, i = tree2.query(xy)
                dz = tgt[i, 2] - s[:, 2]
                off = float(np.median(dz))
                score = float(np.median(np.abs(dz - off))) + \
                    0.1 * float(np.median(d))
                best.append((score, a, cx, cy, off))
    best.sort(key=lambda b: b[0])
    out = []
    c0 = (s[:, :2].min(0) + s[:, :2].max(0)) / 2
    for score, a, cx, cy, off in best[:5]:
        R = np.array([[math.cos(a), -math.sin(a), 0],
                      [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        t = np.array([cx, cy, off]) - R @ np.array([c0[0], c0[1], 0])
        out.append(to_matrix(R, t))
    return out


def auto_align(src, tree, tgt, max_d):
    """Coarse search, then ICP from the best starts."""
    best = None
    nrm = normals_of(tgt, tree)
    for M0 in coarse_search(src, tgt):
        M, rms, used = icp_refine(src, tree, tgt, M0, 60,
                                  max_d, nrm=nrm)
        if best is None or rms < best[1]:
            best = (M, rms, used)
    return best


def rg_transform(M):
    x = rg.Transform(1.0)
    for i in range(4):
        for j in range(4):
            setattr(x, "M%d%d" % (i, j), float(M[i, j]))
    return x
