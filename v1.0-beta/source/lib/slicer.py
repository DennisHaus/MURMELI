

# ======================================================== slicer
# A small slicer for height fields (terrain tiles have no
# overhangs): every layer is the region where the top surface is
# higher than the layer. Perimeters are lines of equal distance
# to the edge, infill is rectilinear.

FIL_AREA = math.pi * (1.75 / 2.0) ** 2


def line_area(w, h):
    """Cross-section of an extruded line (rounded rectangle)."""
    return (w - h) * h + math.pi * (h / 2.0) ** 2


def _iso_loops(F, level, r, x0, y0):
    """Closed curves of F at level -> list of (k, 2) in mm."""
    out = []
    for L in iso_lines(F, level):
        if L.shape[0] < 4:
            continue
        P = np.column_stack([x0 + L[:, 1] * r, y0 + L[:, 0] * r])
        out.append(P)
    return out


def _simplify_loop(P, tol):
    """Drop points that lie on a straight line (keeps shape)."""
    if P.shape[0] < 5:
        return P
    keep = [0]
    for k in range(1, P.shape[0] - 1):
        a = P[keep[-1]]
        b = P[k + 1]
        ab = b - a
        L = math.hypot(ab[0], ab[1])
        if L < 1e-9:
            continue
        q = P[keep[-1] + 1:k + 1] - a
        d = np.abs(q[:, 0] * ab[1] - q[:, 1] * ab[0]) / L
        if d.max() > tol:
            keep.append(k)
    keep.append(P.shape[0] - 1)
    return P[keep]


def _scan_lines(mask, r, x0, y0, spacing, angle, phase=0.0):
    """Infill segments inside a boolean mask (grid cell r)."""
    ny, nx = mask.shape
    if not mask.any():
        return []
    ca, sa = math.cos(angle), math.sin(angle)
    W, H = nx * r, ny * r
    cx, cy = x0 + W / 2.0, y0 + H / 2.0
    R = math.hypot(W, H) / 2.0 + spacing
    vs = np.arange(-R + (phase % spacing), R, spacing)
    us = np.arange(-R, R, r / 2.0)
    U, Vv = np.meshgrid(us, vs)
    X = cx + U * ca - Vv * sa
    Y = cy + U * sa + Vv * ca
    ci = np.rint((X - x0) / r).astype(np.int64)
    ri = np.rint((Y - y0) / r).astype(np.int64)
    ok = (ci >= 0) & (ci < nx) & (ri >= 0) & (ri < ny)
    inside_ = np.zeros(X.shape, dtype=bool)
    inside_[ok] = mask[ri[ok], ci[ok]]
    pad = np.pad(inside_, ((0, 0), (1, 1)))
    d = np.diff(pad.astype(np.int8), axis=1)
    segs = []
    for k in range(d.shape[0]):
        st = np.flatnonzero(d[k] == 1)
        en = np.flatnonzero(d[k] == -1) - 1
        if st.size == 0:
            continue
        run = []
        for a, b in zip(st.tolist(), en.tolist()):
            if b - a < 2:
                continue
            run.append(np.array([[X[k, a], Y[k, a]],
                                 [X[k, b], Y[k, b]]]))
        if k % 2 == 1:
            run = [s_[::-1] for s_ in run[::-1]]
        segs += run
    return segs


def around(R, r, x0, y0, sp_, p):
    """Lines around the tile on the bed: a brim that holds the
    corners down, or one loop at a distance to start the flow."""
    n = int(round(p.get("brim", 0.0) / sp_))
    far = [i * sp_ + sp_ * 0.5 for i in range(n - 1, -1, -1)] or [
        p.get("skirt", 4.0)]
    pad = int(math.ceil((max(far) + 1.0) / r)) + 2
    D = ndimage.distance_transform_edt(~np.pad(R, pad)) * r - r / 2.0
    out = []
    for q in far:
        for L in _iso_loops(D, q, r, x0 - pad * r, y0 - pad * r):
            out.append(("brim", _simplify_loop(L, r / 4.0), True))
    return out


def slice_tile(top, r, x0, y0, p):
    """Height field 'top' (mm, NaN = outside) on a grid with cell
    r and origin x0, y0 -> list of layers; each layer is a list
    of (kind, points (k, 2), closed)."""
    h, h1 = p["layer"], p["first"]
    w = p["width"]
    ny, nx = top.shape
    T = np.where(np.isnan(top), -1.0, top)
    zmax = float(np.nanmax(top))
    zs = [h1]
    while zs[-1] + h <= zmax + 1e-6:
        zs.append(zs[-1] + h)
    layers = []
    cache = {}
    for k, z in enumerate(zs):
        mid = z - (h1 if k == 0 else h) / 2.0
        R = T >= mid
        if not R.any():
            break
        solid_top = (T < z + p["top"]) & R
        bottom = k < p["bottom"]
        key = (hash(np.packbits(R).tobytes()),
               hash(np.packbits(solid_top).tobytes())
               if not bottom else 1, k % 2, bottom, k == 0)
        if key in cache:
            layers.append((z, cache[key]))
            continue
        Rp = np.pad(R, 1)
        D = ndimage.distance_transform_edt(Rp) * r - r / 2.0
        hk = h1 if k == 0 else h
        # the first layer has wider lines: they lie further apart
        w = p["width_first"] if k == 0 else p["width"]
        sp_ = w - hk * (1.0 - math.pi / 4.0)     # line spacing
        paths = []
        if k == 0:
            paths += around(R, r, x0, y0, sp_, p)
        for i in range(p["perimeters"] - 1, -1, -1):
            for L in _iso_loops(D, w / 2.0 + i * sp_, r,
                                x0 - r, y0 - r):
                kind = "outer" if i == 0 else "inner"
                paths.append((kind, _simplify_loop(L, r / 4.0),
                              True))
        edge_in = w / 2.0 + (p["perimeters"] - 1) * sp_ + sp_ * 0.85
        inner = (D >= edge_in)[1:-1, 1:-1]
        solid = inner & (solid_top | bottom)
        sparse = inner & ~solid
        ang = math.radians(45.0 if k % 2 == 0 else 135.0)
        for L in _scan_lines(solid, r, x0, y0, sp_, ang):
            paths.append(("solid", L, False))
        if p["infill"] > 0 and sparse.any():
            sp = sp_ / max(p["infill"], 0.02)
            for L in _scan_lines(sparse, r, x0, y0, sp, ang):
                paths.append(("infill", L, False))
        cache[key] = paths
        layers.append((z, paths))
    return layers


class GcodeWriter(object):
    def __init__(self, p):
        self.p = p
        self.lines = []
        self.x = self.y = None
        self.z = 0.0
        self.e_total = 0.0
        self.time = 0.0
        self.retracted = False

    def add(self, s):
        self.lines.append(s)

    def travel(self, x, y):
        p = self.p
        if self.x is not None:
            d = math.hypot(x - self.x, y - self.y)
            if d < 1e-6:
                return
            long_ = d > p["retract_min"]
            if long_ and not self.retracted:
                self.add("G1 E-{:.3f} F{:.0f}".format(
                    p["retract"], p["retract_speed"] * 60))
                self.retracted = True
                self.time += 2 * p["retract"] / p["retract_speed"]
            if long_:
                self.add("G1 Z{:.3f} F{:.0f}".format(
                    self.z + p["hop"], 600 * 12))
                self.time += 2 * p["hop"] / 120.0
            self.add("G0 X{:.3f} Y{:.3f} F{:.0f}".format(
                x, y, p["travel"] * 60))
            if long_:
                self.add("G1 Z{:.3f} F{:.0f}".format(self.z, 7200))
            self.time += self.takes(d, p["travel"])
        else:
            self.add("G0 X{:.3f} Y{:.3f} F{:.0f}".format(
                x, y, p["travel"] * 60))
        self.x, self.y = x, y

    def takes(self, d, speed):
        """Seconds for a way of d mm from stop to stop."""
        a = self.p.get("accel", 2000.0)
        if d < speed * speed / a:
            return 2.0 * math.sqrt(d / a)
        return d / speed + speed / a

    def extrude(self, P, speed, e_mm):
        if self.retracted:
            self.add("G1 E{:.3f} F{:.0f}".format(
                self.p["retract"], self.p["retract_speed"] * 60))
            self.retracted = False
        self.add("G1 F{:.0f}".format(speed * 60))
        for q in P[1:]:
            d = math.hypot(q[0] - self.x, q[1] - self.y)
            if d < 1e-4:
                continue
            e = d * e_mm
            self.add("G1 X{:.3f} Y{:.3f} E{:.5f}".format(
                q[0], q[1], e))
            self.e_total += e
            # corners slow the head down a little
            self.time += d / speed + 0.004
            self.x, self.y = q[0], q[1]

    def layer(self, k, z, paths, first):
        p = self.p
        self.z = z
        self.add(";LAYER:{}".format(k))
        self.add("G1 Z{:.3f} F{:.0f}".format(z, 720))
        if k == 1:
            self.add(p["fan_on"])
        h = p["first"] if first else p["layer"]
        w = p["width_first"] if first else p["width"]
        e_mm = line_area(w, h) / FIL_AREA * p.get("flow", 1.0)
        # a small layer needs time to cool
        way = sum(float(np.hypot(*np.diff(P, axis=0).T).sum())
                  / (p["speed_first"] if first else p["speed_" + kd])
                  for kd, P, _ in paths)
        slow = 1.0
        if not first and 0 < way < p.get("layer_time", 0.0):
            slow = max(way / p["layer_time"], 0.2)
        for kind, P, closed in paths:
            if closed:
                # seam at the point nearest the back left corner
                j = int(np.argmin((P[:, 0] - p["seam"][0]) ** 2
                                  + (P[:, 1] - p["seam"][1]) ** 2))
                P = np.vstack([P[j:-1], P[:j + 1]])
            sp = p["speed_first"] if first else \
                max(10.0, slow * p["speed_" + kind])
            self.travel(float(P[0, 0]), float(P[0, 1]))
            self.extrude(P, sp, e_mm)


def gcode_for(layers, p, dx, dy, name):
    """Layers (from slice_tile) -> G-code text and statistics."""
    g = GcodeWriter(p)
    g.add("; MURMELI 1.0 terrain tile {}".format(name))
    g.add("; printer: {}".format(p["name"]))
    g.add("; layer {:.2f} mm, {} perimeters, infill {:.0f} %"
          .format(p["layer"], p["perimeters"], p["infill"] * 100))
    for s in p["start"].strip().splitlines():
        g.add(s.strip())
    g.add("G92 E0")
    for k, (z, paths) in enumerate(layers):
        moved = [(kd, P + (dx, dy), c) for kd, P, c in paths]
        g.layer(k, z, moved, k == 0)
    for s in p["end"].strip().splitlines():
        g.add(s.strip())
    grams = g.e_total * FIL_AREA / 1000.0 * p.get("density", 1.24)
    return "\n".join(g.lines) + "\n", g.time / 60.0, grams
