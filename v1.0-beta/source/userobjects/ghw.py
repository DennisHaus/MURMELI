"""Minimal writer for Grasshopper GH_IO binary archives."""
import struct, zlib, uuid


def s7(txt):
    b = txt.encode("utf-8")
    n = len(b)
    out = bytearray()
    while True:
        c = n & 0x7F
        n >>= 7
        if n:
            out.append(c | 0x80)
        else:
            out.append(c)
            break
    return bytes(out) + b


def w_item(name, idx, t, v):
    out = s7(name) + struct.pack("<ii", idx, t)
    if t == 10:
        out += s7(v)
    elif t in (20, 37):
        out += struct.pack("<i", len(v)) + bytes(v)
    elif t == 9:
        out += uuid.UUID(v).bytes_le
    elif t == 1:
        out += bytes([1 if v else 0])
    elif t == 3:
        out += struct.pack("<i", v)
    elif t == 6:
        out += struct.pack("<d", v)
    elif t == 5:
        out += struct.pack("<f", v)
    elif t == 21:
        out += struct.pack("<i", len(v))
        out += struct.pack("<%dd" % len(v), *v)
    else:
        out += bytes(v)
    return out


def w_chunk(c):
    out = s7(c["name"]) + struct.pack(
        "<iii", c["index"], len(c["items"]), len(c["chunks"]))
    for it in c["items"]:
        out += w_item(*it)
    for ch in c["chunks"]:
        out += w_chunk(ch)
    return out


def deflate(b):
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    return co.compress(b) + co.flush()
