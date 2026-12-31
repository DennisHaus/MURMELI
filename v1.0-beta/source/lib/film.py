

# ================================================== films (video)
# A film is everything a component shows over time, worked out
# once. It is kept in scriptcontext.sticky; the 'film' output
# carries a short text with its key. Export Video reads it.
#
# film = {"name", "unit", "t0", "t1", "legend", "layers": [...]}
# layers:
#   grid    x0, y0, cell, times, values (list of (ny, nx)),
#           pal, lo, hi, cut (below = transparent), alpha
#   tracks  xyz (m, K, 3) NaN = gone, times (K,), pal, tail,
#           size (in model units)
#   lines   pts (list of (k, 3)), tv (list of (k,)) appearance
#           time per vertex, style 'grow' or 'flow', rgb, width
#           (model units), period (flow: dash length)
#   images  x0, y0, x1, y1, times, rgb (list of (ny, nx, 3),
#           first row in the south), fading into each other
#   strokes pts (list of (k, 3)), width (list, model units),
#           t_on, t_off (lists), rgb, taper

FILM_PREFIX = "MURMELI film"


def film_key(name=""):
    """One key per component and film name (a component can
    publish more than one film)."""
    try:
        k = "murmeli_film_" + str(ghenv.Component.InstanceGuid)
    except Exception:
        k = "murmeli_film_0"
    return k + ("_" + name.replace(" ", "_") if name else "")


def film_publish(film):
    """Keep the film for Export Video -> short text token."""
    import scriptcontext as sc
    key = film_key(film.get("name", ""))
    sc.sticky[key] = film
    n = len(film.get("layers", []))
    return "{} | {} | {:g}-{:g} {} | {} layer(s) | {}".format(
        FILM_PREFIX, film.get("name", ""), film["t0"], film["t1"],
        film.get("unit", ""), n, key)


def film_load(tokens):
    import scriptcontext as sc
    out = []
    for t in tokens:
        t = str(t)
        if not t.startswith(FILM_PREFIX):
            continue
        key = t.split("|")[-1].strip()
        f = sc.sticky.get(key)
        if f is not None:
            out.append(f)
    return out


# ================================================ fields (rasters)
# A field is a raster of values a component worked out (soil
# loss, change in height, water speed), kept like a film: the
# 'field' output carries a short text with its key. Hachures,
# Currents and others read it.
#
# field = {"name", "unit", "x0", "y0", "cell", "values" (ny, nx),
#          "signed" (True: + and - mean different things),
#          optional "z" (ground), flow fields also "times",
#          "h", "vx", "vy" (lists of rasters, m and m/s)}

FIELD_PREFIX = "MURMELI field"


def field_publish(field):
    import scriptcontext as sc
    key = film_key("field_" + field.get("name", ""))
    sc.sticky[key] = field
    return "{} | {} | {} | {}".format(
        FIELD_PREFIX, field.get("name", ""), field.get("unit", ""),
        key)


def field_load(tokens):
    import scriptcontext as sc
    out = []
    for t in tokens:
        t = str(t)
        if not t.startswith(FIELD_PREFIX):
            continue
        f = sc.sticky.get(t.split("|")[-1].strip())
        if f is not None:
            out.append(f)
    return out


def field_at(f, xy, grid=None, order=1):
    """Values of a field raster at xy (n, 2), NaN outside."""
    from scipy import ndimage as _nd
    a = np.asarray(f["values"] if grid is None else grid, float)
    xy = np.asarray(xy, float).reshape(-1, 2)
    r = (xy[:, 1] - f["y0"]) / f["cell"]
    c = (xy[:, 0] - f["x0"]) / f["cell"]
    ok = (r >= -0.5) & (c >= -0.5) & (r <= a.shape[0] - 0.5) & \
        (c <= a.shape[1] - 0.5)
    v = _nd.map_coordinates(np.nan_to_num(a), [r, c], order=order,
                            mode="nearest")
    nanm = _nd.map_coordinates(np.isnan(a).astype(float), [r, c],
                               order=1, mode="nearest") > 0.5
    v[~ok | nanm] = np.nan
    return v
