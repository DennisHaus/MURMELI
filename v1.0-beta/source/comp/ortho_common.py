

# ================================================= orthophotos

import System.IO
import System.Net

WMS = ("https://wms.geo.admin.ch/?SERVICE=WMS&VERSION=1.3.0"
       "&REQUEST=GetMap&LAYERS={layer}&STYLES=&CRS=EPSG:2056"
       "&BBOX={e0:.3f},{n0:.3f},{e1:.3f},{n1:.3f}"
       "&WIDTH={w}&HEIGHT={h}&FORMAT={fmt}&TRANSPARENT=false")
ORTHO_LAYERS = ["ch.swisstopo.swissimage",
                "ch.swisstopo.pixelkarte-farbe",
                "ch.swisstopo.pixelkarte-grau",
                "ch.blw.erosion",
                "ch.blw.erosion-quantitativ"]
ORTHO_DESCRIPTIONS = {
    "ortho": (
        "True = colour the points with the SWISSIMAGE\n"
        "orthophoto (needs internet; default False).\n"
        "Orthophotos saved by swisstopo Download ('ortho')\n"
        "are used on their own, offline; False = never."),
    "pixel": (
        "Pixel size of the orthophoto in m (default 0.25).\n"
        "Smaller = sharper colours, slower download."),
}


def download_bytes(url):
    """-> .NET byte[] (no copy through Python)."""
    wc = System.Net.WebClient()
    wc.Headers.Add("User-Agent", "MURMELI Grasshopper plug-in")
    try:
        return wc.DownloadData(url)
    finally:
        wc.Dispose()


def _decode_sd(data):
    """JPEG/PNG bytes -> (h, w, 3) uint8 with System.Drawing."""
    import System.Drawing.Imaging as sdi
    ms = System.IO.MemoryStream(data)
    bmp = sd.Bitmap(ms)
    try:
        w, h = bmp.Width, bmp.Height
        rect = sd.Rectangle(0, 0, w, h)
        bd = bmp.LockBits(rect, sdi.ImageLockMode.ReadOnly,
                          sdi.PixelFormat.Format24bppRgb)
        try:
            stride = abs(bd.Stride)
            buf = np.empty(stride * h, dtype=np.uint8)
            ctypes.memmove(buf.ctypes.data, bd.Scan0.ToInt64(),
                           stride * h)
        finally:
            bmp.UnlockBits(bd)
    finally:
        bmp.Dispose()
    img = buf.reshape(h, stride)[:, :w * 3].reshape(h, w, 3)
    return img[:, :, ::-1].copy()


def _decode_eto(data):
    """Same with Eto (Rhino for Mac)."""
    import Eto.Drawing as ed
    ms = System.IO.MemoryStream(data)
    bmp = ed.Bitmap(ms)
    bd = bmp.Lock()
    try:
        w, h = bmp.Width, bmp.Height
        stride = bd.ScanWidth
        bpp = bd.BytesPerPixel
        buf = np.empty(stride * h, dtype=np.uint8)
        ctypes.memmove(buf.ctypes.data, bd.Data.ToInt64(),
                       stride * h)
        # find the byte order of this platform
        probe = int(bd.TranslateArgbToData(-15654349))  # FF112233
        bts = [(probe >> (8 * k)) & 255 for k in range(4)]
        pos = {v: k for k, v in enumerate(bts)}
        ir, ig, ib = pos.get(0x11, 2), pos.get(0x22, 1), \
            pos.get(0x33, 0)
        flipped = bool(getattr(bd, "Flipped", False))
    finally:
        bd.Dispose()
    px = buf.reshape(h, stride)[:, :w * bpp].reshape(h, w, bpp)
    img = np.stack([px[:, :, ir], px[:, :, ig], px[:, :, ib]], 2)
    return img[::-1].copy() if flipped else img.copy()


def decode_image(data):
    try:
        return _decode_sd(data)
    except Exception:
        return _decode_eto(data)


class Ortho(object):
    """An orthophoto over an LV95 rectangle, fetched in tiles."""

    def __init__(self, e0, n0, e1, n1, px=0.25, layer=0,
                 max_px=2000, max_total=12000):
        span = max(e1 - e0, n1 - n0)
        if span / px > max_total:
            px = span / max_total
            warn("Orthophoto pixel raised to {:.2f} m for this "
                 "large area.".format(px))
        self.px = px
        self.e0, self.n1 = e0, n1
        W = max(1, int(math.ceil((e1 - e0) / px)))
        H = max(1, int(math.ceil((n1 - n0) / px)))
        self.img = np.zeros((H, W, 3), dtype=np.uint8)
        lay = ORTHO_LAYERS[min(max(layer, 0),
                               len(ORTHO_LAYERS) - 1)]
        for r0 in range(0, H, max_px):
            for c0 in range(0, W, max_px):
                h = min(max_px, H - r0)
                w = min(max_px, W - c0)
                url = WMS.format(
                    layer=lay, w=w, h=h,
                    fmt="image/jpeg" if layer < 3 else "image/png",
                    e0=e0 + c0 * px, e1=e0 + (c0 + w) * px,
                    n1=n1 - r0 * px, n0=n1 - (r0 + h) * px)
                tile = decode_image(download_bytes(url))
                th, tw = tile.shape[:2]
                self.img[r0:r0 + min(h, th),
                         c0:c0 + min(w, tw)] = tile[:h, :w]

    def colors_at(self, E, N):
        """Colour of each LV95 point -> r, g, b arrays."""
        c = np.clip(((E - self.e0) / self.px).astype(np.int64), 0,
                    self.img.shape[1] - 1)
        r = np.clip(((self.n1 - N) / self.px).astype(np.int64), 0,
                    self.img.shape[0] - 1)
        rgb = self.img[r, c]
        return rgb[:, 0], rgb[:, 1], rgb[:, 2]


def ortho_for(E, N, px, layer=0, pad=2.0):
    return Ortho(float(E.min()) - pad, float(N.min()) - pad,
                 float(E.max()) + pad, float(N.max()) + pad,
                 px, layer)


def in_switzerland(E, N):
    return (2400000 < float(np.median(E)) < 2900000
            and 1050000 < float(np.median(N)) < 1350000)


# ---------------------------------- orthophotos next to the files

def save_sidecars(path, e0, n0, e1, n1, px=0.25, max_px=2000):
    """SWISSIMAGE for an LV95 box saved next to 'path' as
    <stem>_ortho_<r>_<c>.jpg with world files (.jgw)."""
    stem = os.path.splitext(path)[0]
    if stem.lower().endswith((".copc", ".xyz", ".las")):
        stem = os.path.splitext(stem)[0]
    W = max(1, int(math.ceil((e1 - e0) / px)))
    H = max(1, int(math.ceil((n1 - n0) / px)))
    n = 0
    for r0 in range(0, H, max_px):
        for c0 in range(0, W, max_px):
            h, w = min(max_px, H - r0), min(max_px, W - c0)
            fn = "{}_ortho_{}_{}.jpg".format(stem, r0 // max_px,
                                             c0 // max_px)
            if not os.path.exists(fn):
                url = WMS.format(
                    layer=ORTHO_LAYERS[0], w=w, h=h,
                    fmt="image/jpeg", e0=e0 + c0 * px,
                    e1=e0 + (c0 + w) * px, n1=n1 - r0 * px,
                    n0=n1 - (r0 + h) * px)
                data = download_bytes(url)
                System.IO.File.WriteAllBytes(fn, data)
                with open(fn[:-4] + ".jgw", "w") as fh:
                    fh.write("{0:.6f}\n0\n0\n{1:.6f}\n"
                             "{2:.4f}\n{3:.4f}\n".format(px, -px,
                                         e0 + (c0 + 0.5) * px,
                                         n1 - (r0 + 0.5) * px))
            n += 1
    return n


def sidecar_images(files):
    """Orthophotos saved by the download for these files."""
    import glob as _g
    out = []
    for f in files:
        stem = os.path.splitext(f)[0]
        if stem.lower().endswith((".copc", ".xyz", ".las")):
            stem = os.path.splitext(stem)[0]
        for jpg in sorted(_g.glob(stem + "_ortho_*.jpg")):
            jgw = jpg[:-4] + ".jgw"
            if os.path.exists(jgw):
                out.append((jpg, jgw))
    return out


def sidecar_colors(files, E, N):
    """Colours from the saved orthophotos -> (r, g, b) or None if
    some points are not covered."""
    imgs = sidecar_images(files)
    if not imgs:
        return None
    rgb = np.zeros((E.size, 3), dtype=np.uint8)
    have = np.zeros(E.size, dtype=bool)
    for jpg, jgw in imgs:
        v = [float(x) for x in open(jgw).read().split()[:6]]
        px, py, x0, y0 = v[0], v[3], v[4], v[5]
        img = decode_image(System.IO.File.ReadAllBytes(jpg))
        h, w = img.shape[:2]
        c = np.floor((E - x0) / px + 0.5).astype(np.int64)
        r = np.floor((N - y0) / py + 0.5).astype(np.int64)
        ok = (c >= 0) & (r >= 0) & (c < w) & (r < h) & ~have
        rgb[ok] = img[r[ok], c[ok]]
        have |= ok
    if have.mean() < 0.98:
        return None
    return rgb[:, 0], rgb[:, 1], rgb[:, 2]
