# ================================================ sun and horizon

def lv95_lonlat(e, n):
    """LV95 -> longitude, latitude (swisstopo's formula)."""
    y, x = (e - 2600000.0) / 1e6, (n - 1200000.0) / 1e6
    lon = (2.6779094 + 4.728982 * y + 0.791484 * y * x
           + 0.1306 * y * x * x - 0.0436 * y ** 3)
    lat = (16.9023892 + 3.238272 * x - 0.270978 * y * y
           - 0.002528 * x * x - 0.0447 * y * y * x
           - 0.0140 * x ** 3)
    return lon * 100 / 36.0, lat * 100 / 36.0


def sun_at(day, hour_utc, lat, lon):
    """Height and direction (from north, clockwise) of the sun in
    degrees, with refraction (after NOAA)."""
    jd = day.toordinal() + 1721424.5 + hour_utc / 24.0
    T = (jd - 2451545.0) / 36525.0
    L = (280.46646 + T * (36000.76983 + 0.0003032 * T)) % 360
    M = math.radians(357.52911 + T * (35999.05029
                                      - 0.0001537 * T))
    ec = 0.016708634 - T * (0.000042037 + 1.267e-7 * T)
    C = (math.sin(M) * (1.914602 - T * (0.004817 + 1.4e-5 * T))
         + math.sin(2 * M) * (0.019993 - 0.000101 * T)
         + math.sin(3 * M) * 0.000289)
    om = math.radians(125.04 - 1934.136 * T)
    lam = math.radians(L + C - 0.00569 - 0.00478 * math.sin(om))
    ob = math.radians(23.0 + (26.0 + (21.448 - T * (
        46.815 + T * (0.00059 - 0.001813 * T))) / 60.0) / 60.0
        + 0.00256 * math.cos(om))
    dec = math.asin(math.sin(ob) * math.sin(lam))
    y = math.tan(ob / 2) ** 2
    L0 = math.radians(L)
    eq = 4 * math.degrees(
        y * math.sin(2 * L0) - 2 * ec * math.sin(M)
        + 4 * ec * y * math.sin(M) * math.cos(2 * L0)
        - 0.5 * y * y * math.sin(4 * L0)
        - 1.25 * ec * ec * math.sin(2 * M))
    ha = math.radians((hour_utc * 60 + eq + 4 * lon) / 4.0 - 180)
    la = math.radians(lat)
    s = (math.sin(la) * math.sin(dec)
         + math.cos(la) * math.cos(dec) * math.cos(ha))
    alt = math.degrees(math.asin(max(-1.0, min(1.0, s))))
    az = math.degrees(math.atan2(
        -math.sin(ha) * math.cos(dec),
        math.cos(la) * math.sin(dec)
        - math.sin(la) * math.cos(dec) * math.cos(ha))) % 360
    if alt > -1.0:
        alt += 1.02 / math.tan(math.radians(
            alt + 10.3 / (alt + 5.11))) / 60.0
    return alt, az


def zone_hours(day):
    """Clock in Central Europe minus UTC: 1, in summer 2."""
    import datetime
    a = datetime.date(day.year, 3, 31)
    a -= datetime.timedelta((a.weekday() + 1) % 7)
    b = datetime.date(day.year, 10, 31)
    b -= datetime.timedelta((b.weekday() + 1) % 7)
    return 2.0 if a <= day < b else 1.0


def read_day(text):
    """2026-06-21, 21.6.2026, 21.6. or 06-21 -> date (this year
    when none is given)."""
    import datetime
    s = str(text).strip()[:10].strip()
    y = datetime.date.today().year
    for t, f in ((s, "%Y-%m-%d"), (s, "%d.%m.%Y"),
                 ("{}-{}".format(y, s), "%Y-%m-%d"),
                 ("{}{}".format(s if s.endswith(".") else s + ".",
                                y), "%d.%m.%Y")):
        try:
            return datetime.datetime.strptime(t, f).date()
        except ValueError:
            continue
    return None


def read_hour(text):
    """14:30, 14.5 or 14 -> 14.5, None when it is no time."""
    s = str(text).strip().lower().replace("h", ":").rstrip(":")
    try:
        if ":" in s:
            a, b = s.split(":")[:2]
            q = int(a) + int(b or 0) / 60.0
        else:
            q = float(s)
    except ValueError:
        return None
    return q if 0 <= q <= 24 else None


def clock(h):
    m = int(round(h * 60))
    return "{:02d}:{:02d}".format(m // 60, m % 60)


def tops_of(name, g, ground, quiet=False):
    """Highest point of the objects on an input in every cell of
    the raster g (NaN = none): clouds, meshes, Breps; points
    stand for a tree of 'tree_h' metres."""
    H = np.full(ground.shape, np.nan)
    ny, nx = H.shape
    n = 0
    singles = []
    for x in resolve(raw_items(name)):
        if x is None:
            continue
        P = None
        if isinstance(x, rg.PointCloud):
            P = pts_to_np(x.GetPoints())
        else:
            p = to_point(x)
            if p is not None:
                singles.append((p.X, p.Y, p.Z))
                continue
        if P is not None and len(P):
            i = np.rint((P[:, 0] - g.xs[0]) / g.cell).astype(int)
            j = np.rint((P[:, 1] - g.ys[0]) / g.cell).astype(int)
            k = (i >= 0) & (j >= 0) & (i < nx) & (j < ny)
            q = np.full(H.size, -np.inf)
            np.maximum.at(q, j[k] * nx + i[k], P[k, 2])
            q = q.reshape(H.shape)
            full = np.isfinite(q)
            # close the pores of a thin cloud
            m = ndimage.binary_closing(np.pad(full, 1))[
                1:-1, 1:-1] & ~full
            r = ndimage.maximum_filter(q, 3)
            q = np.where(m, r, q)
            H = np.fmax(H, np.where(np.isfinite(q), q, np.nan))
            n += int(k.sum())
            continue
        for m in to_meshes(x, True):
            if usable(m):
                H = np.fmax(H, g.sample(m))
                n += 1
    return H, n, np.array(singles, float).reshape(-1, 3)


class Horizon(object):
    """How high the horizon stands in a direction, for every cell:
    solid things, and trees that let some light through."""

    def __init__(self, g, ground, solid, trees, around, unit):
        self.g, self.unit = g, unit
        self.ok = ~np.isnan(ground)
        lo = float(np.nanmin(ground))
        self.z = np.where(self.ok, ground, lo)
        S = np.fmax(ground, solid)
        self.S = np.where(np.isnan(S), -1e9, S)
        T = np.where(np.isnan(trees), -1e9, trees)
        self.T = T if (T > self.S).any() else None
        # the land around joins the raster of the site for some
        # way, further out it is looked at more coarsely
        self.p = p = 0
        S = self.S
        if around is not None:
            self.p = p = int(min(300, max(S.shape),
                                 math.ceil(1500.0 / unit
                                           / g.cell)))
            A, x0, y0, c = around
            S = np.pad(S, p, constant_values=-1e9)
            J, I = np.mgrid[0:S.shape[0], 0:S.shape[1]]
            h = ndimage.map_coordinates(
                A, [(g.ys[0] + (J - p) * g.cell - y0) / c,
                    (g.xs[0] + (I - p) * g.cell - x0) / c],
                order=1, mode="constant", cval=-1e9)
            S = np.where((S < -1e8) & (h > -1e8), h, S)
            X = x0 + np.arange(A.shape[1]) * c
            Y = y0 + np.arange(A.shape[0]) * c
            r = p * g.cell
            A = A.copy()
            A[np.ix_((Y > g.ys[0] - r) & (Y < g.ys[-1] + r),
                     (X > g.xs[0] - r) & (X < g.xs[-1] + r))] \
                = -1e9
            around = (A, x0, y0, c)
        # wider steps far away look at the highest of their cells
        self.wide = [1, 3, 5, 9, 17, 33]
        self.lS = [S] + [ndimage.maximum_filter(S, w)
                         for w in self.wide[1:]]
        if self.T is not None:
            self.lT = [self.T] + [ndimage.maximum_filter(
                self.T, w) for w in self.wide[1:]]
        self.around = around
        self.memo = {}

    def look(self, az):
        """Tangent of the horizon to the grid direction az
        (degrees): (solid, trees or None)."""
        key = round(az * 4) / 4.0
        if key in self.memo:
            return self.memo[key]
        ny, nx = self.z.shape
        dx = math.sin(math.radians(az))
        dy = math.cos(math.radians(az))
        # steps along the main axis hit every cell on the way
        f = max(abs(dx), abs(dy))
        out = [np.full(self.z.shape, -9.0, np.float32), None]
        if self.T is not None:
            out[1] = np.full(self.z.shape, -9.0, np.float32)
        r, p = 0.0, self.p
        while True:
            step = 1.0 / f if r < 30 else r * 0.12
            r += step
            i, j = int(round(dx * r)), int(round(dy * r))
            if abs(i) >= nx + p or abs(j) >= ny + p:
                break
            k = 0
            while k < 5 and self.wide[k] < 0.7 * step:
                k += 1
            # the cells that still see something at this distance
            a = (slice(max(0, -j - p), ny - max(0, j - p)),
                 slice(max(0, -i - p), nx - max(0, i - p)))
            b = tuple(slice(q.start + o + p, q.stop + o + p)
                      for q, o in zip(a, (j, i)))
            d = math.hypot(i, j) * self.g.cell
            z = self.z[a]
            np.maximum(out[0][a], (self.lS[k][b] - z) / d,
                       out=out[0][a])
            if out[1] is not None and abs(i) < nx and abs(j) < ny:
                a = (slice(max(0, -j), ny - max(0, j)),
                     slice(max(0, -i), nx - max(0, i)))
                b = (slice(max(0, j), ny - max(0, -j)),
                     slice(max(0, i), nx - max(0, -i)))
                np.maximum(out[1][a], (self.lT[k][b]
                                       - self.z[a]) / d,
                           out=out[1][a])
        if self.around is not None:
            out[0] = np.maximum(out[0], self.mountains(az))
        if len(self.memo) < 200:
            self.memo[key] = tuple(out)
        return tuple(out)

    def mountains(self, az):
        """The horizon of the land around, at a few places and
        three heights, blended over the site."""
        A, x0, y0, c = self.around
        g = self.g
        X = np.linspace(g.xs[0], g.xs[-1], 7)
        Y = np.linspace(g.ys[0], g.ys[-1], 7)
        lo = float(self.z[self.ok].min())
        hi = max(float(self.z[self.ok].max()), lo + 1.0)
        Z = np.linspace(lo, hi, 3)
        yy, xx, zz = np.meshgrid(Y, X, Z, indexing="ij")
        dx = math.sin(math.radians(az))
        dy = math.cos(math.radians(az))
        t = np.full(yy.shape, -9.0)
        d = max(c, self.p * g.cell * 0.9)
        top = math.hypot(*A.shape) * c
        while d < top:
            r = (yy + dy * d - y0) / c
            q = (xx + dx * d - x0) / c
            h = ndimage.map_coordinates(
                A, [r, q], order=1, mode="constant", cval=-1e9)
            m = d * self.unit
            # the earth bends away under far mountains
            h = h - 0.87 * m * m / 12742000.0 / self.unit
            t = np.maximum(t, (h - zz) / d)
            d += max(c, 0.03 * d)
        ny, nx = self.z.shape
        J, I = np.mgrid[0:ny, 0:nx]
        return ndimage.map_coordinates(
            t, [J * 6.0 / max(1, ny - 1), I * 6.0 / max(1, nx - 1),
                (self.z - lo) / (hi - lo) * 2.0], order=1,
            mode="nearest").astype(np.float32)

    def light(self, alt, az, through):
        """Direct light, 0 to 1, in every cell."""
        if alt <= 0:
            return np.zeros(self.z.shape, np.float32)
        s, t = self.look(az)
        a = math.tan(math.radians(alt))
        # the sun is half a degree wide: soft edges
        w = 0.0047 * (1 + a * a)
        L = np.clip((a - s) / (2 * w) + 0.5, 0, 1)
        if t is not None:
            under = self.T > np.maximum(self.z, self.S) \
                + 2.0 / self.unit
            q = np.clip((a - t) / (2 * w) + 0.5, 0, 1)
            q = np.where(under, 0.0, q)
            L = L * (through + (1 - through) * q)
        return L


def around_raster(name, g):
    """Coarse raster of the land around, empty over the site."""
    m = load_surface(name) if raw_items(name) else None
    if m is None:
        return None
    b = m.GetBoundingBox(True)
    q = Grid(b, max(b.Max.X - b.Min.X, b.Max.Y - b.Min.Y) / 900.0)
    A = q.sample(m)
    A = np.where(np.isnan(A), -1e9, A)
    if not (A > -1e8).any():
        return None
    return A, float(q.xs[0]), float(q.ys[0]), float(q.cell)


