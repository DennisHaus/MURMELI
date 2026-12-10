"""Minimal reader for Grasshopper GH_IO binary archives."""
import struct, zlib, uuid


class R(object):
    def __init__(self, b, p=0):
        self.b, self.p = b, p

    def i32(self):
        v = struct.unpack_from("<i", self.b, self.p)[0]
        self.p += 4
        return v

    def u8(self):
        v = self.b[self.p]
        self.p += 1
        return v

    def s(self):
        n = 0
        shift = 0
        while True:
            c = self.u8()
            n |= (c & 0x7F) << shift
            shift += 7
            if c < 0x80:
                break
        v = self.b[self.p:self.p + n].decode("utf-8", "replace")
        self.p += n
        return v

    def take(self, n):
        v = self.b[self.p:self.p + n]
        self.p += n
        return v


SIZES = {1: 1, 2: 1, 3: 4, 4: 8, 5: 4, 6: 8, 7: 16, 8: 8, 9: 16,
         30: 8, 31: 8, 32: 8, 33: 16, 34: 16, 35: 16, 36: 4,
         50: 16, 51: 24, 52: 32, 53: 16, 54: 24, 55: 32, 60: 16,
         61: 24, 62: 32, 63: 32, 64: 16, 65: 72, 66: 48, 67: 48,
         68: 24, 80: 12, 72: 72}


def read_item(r):
    name = r.s()
    idx = r.i32()
    t = r.i32()
    if t == 10:
        v = r.s()
    elif t in (20, 37):
        n = r.i32()
        v = r.take(n)
    elif t == 21:
        n = r.i32()
        v = struct.unpack_from("<%dd" % n, r.b, r.p)
        r.p += 8 * n
    elif t == 9:
        v = str(uuid.UUID(bytes_le=bytes(r.take(16))))
    elif t == 1:
        v = bool(r.u8())
    elif t == 3:
        v = r.i32()
    elif t == 6:
        v = struct.unpack_from("<d", r.b, r.p)[0]
        r.p += 8
    elif t == 5:
        v = struct.unpack_from("<f", r.b, r.p)[0]
        r.p += 4
    elif t in SIZES:
        v = r.take(SIZES[t])
    elif t == 70:  # string list? guess
        raise ValueError("unknown type %d" % t)
    else:
        raise ValueError("unknown type %d at %d" % (t, r.p))
    return name, idx, t, v


def read_chunk(r):
    name = r.s()
    idx = r.i32()
    nitems = r.i32()
    nchunks = r.i32()
    items = [read_item(r) for _ in range(nitems)]
    chunks = [read_chunk(r) for _ in range(nchunks)]
    return {"name": name, "index": idx, "items": items,
            "chunks": chunks}


def read_archive(b):
    r = R(b)
    return read_chunk(r)


def load(path):
    return read_archive(zlib.decompress(open(path, "rb").read(), -15))


def try_nested(v):
    for w in (-15, 15, 31):
        try:
            x = zlib.decompress(bytes(v), w)
            return read_archive(x)
        except Exception:
            pass
    try:
        return read_archive(bytes(v))
    except Exception:
        return None


def expand(c):
    """Parse nested archives stored in byte-array items."""
    for k, (n, i, t, v) in enumerate(c["items"]):
        if t == 20 and n not in ("Icon", "IconOverride"):
            sub = try_nested(v)
            if sub is not None:
                expand(sub)
                c.setdefault("nested", {})[n] = sub
    for x in c["chunks"]:
        expand(x)
    return c


def item(c, name, default=None):
    for n, i, t, v in c["items"]:
        if n == name:
            return v
    return default


def items(c, name):
    return [(i, v) for n, i, t, v in c["items"] if n == name]


def child(c, name):
    for x in c["chunks"]:
        if x["name"] == name:
            return x
    return None


def children(c, name):
    return [x for x in c["chunks"] if x["name"] == name]
