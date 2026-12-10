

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
