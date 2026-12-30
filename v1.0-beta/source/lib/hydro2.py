

# ============================================ soil, erosion, flood
# Design-scale models: they compare variants and show where and
# when; they are not calibrated hazard assessments.

def tan_slope(zz, cell):
    """tan(slope) of a height raster (NaN = outside)."""
    z = fill_edges(zz, 3)
    z = np.where(np.isnan(z), np.nanmean(z), z)
    gy, gx = np.gradient(z, cell)
    return np.maximum(np.hypot(gx, gy), 1e-3)


def wetness_index(acc_m2, cell_m, tanb):
    """Topographic wetness index ln(a / tan b), a = upstream
    area per unit contour width (m)."""
    a = np.maximum(acc_m2, cell_m * cell_m) / cell_m
    return np.log(a / tanb)


def ls_factor(acc_m2, cell_m, tanb, lmax=300.0):
    """RUSLE slope length and steepness (Moore and Burch 1986),
    upstream length capped at lmax (sheet and rill erosion)."""
    a = np.minimum(np.maximum(acc_m2, cell_m * cell_m) / cell_m,
                   lmax)
    sinb = tanb / np.sqrt(1.0 + tanb * tanb)
    return (a / 22.13) ** 0.4 * (sinb / 0.0896) ** 1.3


def zone_grid(xs, ys, polys, values, default):
    """Raster of a parameter from closed zones (later zones win).
    polys: list of (k, 2+) arrays; values: one value per zone."""
    out = np.full((ys.size, xs.size), float(default))
    if not polys:
        return out
    X, Y = np.meshgrid(xs, ys)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    flat = out.ravel()
    for p, v in zip(polys, values):
        lo, hi = p[:, :2].min(0), p[:, :2].max(0)
        near = ((xy[:, 0] >= lo[0]) & (xy[:, 0] <= hi[0])
                & (xy[:, 1] >= lo[1]) & (xy[:, 1] <= hi[1]))
        if near.any():
            hit = np.zeros(flat.size, dtype=bool)
            hit[near] = in_poly(xy[near], p)
            flat[hit] = float(v)
    return flat.reshape(out.shape)


def mfd_links(filled, recv, cell, p=1.1):
    """Flow links (src, dst, share) of multiple flow directions,
    as in mfd_accumulate."""
    ny, nx = filled.shape
    n = ny * nx
    valid = ~np.isnan(filled)
    fz = np.where(valid, filled, np.inf)
    idx = np.arange(n).reshape(ny, nx)
    pz = np.pad(fz, 1, constant_values=np.inf)
    pi = np.pad(idx, 1, constant_values=-1)
    rr = recv.reshape(ny, nx)
    passes = valid & (rr >= 0)
    tot = np.zeros((ny, nx))
    parts = []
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
    src, dst, val = [], [], []
    for ok, wgt, nb in parts:
        src.append(idx[ok])
        dst.append(nb[ok])
        val.append(wgt[ok] / tot[ok])
    fl = passes & (tot <= 0)
    src.append(idx[fl])
    dst.append(rr[fl])
    val.append(np.ones(int(fl.sum())))
    return (np.concatenate(src), np.concatenate(dst),
            np.concatenate(val))


# ----------------------------------------------------- soil water

COVERS = [
    # name, infiltration capacity mm/h
    ("meadow", 20.0),
    ("forest", 60.0),
    ("field", 10.0),
    ("garden / gravel", 80.0),
    ("compacted soil", 3.0),
    ("paved / roof", 0.5),
]
ROUGHNESS = [0.05, 0.12, 0.06, 0.05, 0.03, 0.015]   # Manning n


def soil_water(twi, infil, rain, dt_h, smax, m, d0, k0=2.0):
    """Saturation excess (TOPMODEL) plus infiltration excess.

    twi: wetness index per cell; infil: capacity mm/h per cell;
    rain: mm per step (list); dt_h: step in hours; smax: soil
    storage in mm; m: decay of storage with the index (mm);
    d0: mean deficit at the start (mm); k0: drainage at full
    storage (mm/h).
    -> list of (saturated mask, runoff mm per cell, mean
    deficit) per step."""
    lam = float(np.nanmean(twi))
    dm = float(d0)
    out = []
    for r in rain:
        d = np.clip(dm + m * (lam - twi), 0.0, smax)
        sat = d <= 1e-6
        cap = np.minimum(infil * dt_h, d)
        inf = np.where(sat, 0.0, np.minimum(r, cap))
        run = r - inf
        dm = max(0.0, dm - float(np.nanmean(inf)))
        dm = min(smax, dm + k0 * math.exp(-dm / max(m, 1e-6)) * dt_h)
        out.append((sat, run, dm))
    return out


def design_storm(total_mm, hours, step_h, shape=1):
    """Rain per step: 0 block (even), 1 peak in the first third
    (typical thunderstorm)."""
    n = max(1, int(round(hours / step_h)))
    if shape == 0:
        w = np.ones(n)
    else:
        t = (np.arange(n) + 0.5) / n
        w = np.exp(-((t - 0.33) / 0.18) ** 2)
    return (w / w.sum() * total_mm).tolist()


# ---------------------------------------------- erosion over time

def laplace(z):
    p = np.pad(z, 1, mode="edge")
    return (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2]
            + p[1:-1, 2:] - 4.0 * z)


def evolve(z0, cell, years, kt, dif, rain=1.0, max_iter=80,
           save=0, report=None, settle=1.0):
    """Erosion and deposition over time.

    Running water cuts with the stream power law: rate = kt *
    sqrt(A) * S in m/yr (A = upstream area in m2, S = slope), so
    water that gathers digs gullies. The soil travels on and
    settles where little water spreads out, and fills hollows
    ('settle' = 0: it is washed away). Solved implicitly from the
    outlets upwards (Braun and Willett 2013; deposition after
    Davy and Lague 2009), stable for any time step. Slopes also
    creep (diffusion dif, m2/yr). Cells at the edge where water
    leaves keep their height (base level).
    -> final heights, saved states [(year, z)], years reached."""
    ok = ~np.isnan(z0)
    z = np.where(ok, z0, np.nanmin(z0)).astype(float)
    ny, nx = z.shape
    edge = np.zeros(z.shape, dtype=bool)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    edge |= ~ndimage.binary_erosion(ok, iterations=1)
    edge &= ok
    inner = ok & ~edge
    if years <= 0 or not inner.any():
        return z0.copy(), [], max(0.0, years)
    near = ndimage.distance_transform_edt(
        ~inner, return_distances=False, return_indices=True)
    per = max(1, int(save))
    n = min(max_iter, int(math.ceil(years / 2.0)))
    n = max(1, int(math.ceil(n / float(per)))) * per
    dt = years / n
    a = cell * cell
    diag = cell * math.sqrt(2.0)
    states = []
    for it in range(n):
        show_progress(it / float(n),
                      "erosion, year {:.0f} of {:.0f}".format(
                          it * dt, years))
        start = z.copy()
        zm = np.where(ok, z, np.nan)
        filled, recv, order = flow_routing(zm, cell)
        acc = mfd_accumulate(filled, recv, order, ok * a, cell)
        acc = np.maximum(np.asarray(acc).ravel(), a)
        idx = np.arange(z.size)
        far = (np.abs(recv // nx - idx // nx)
               + np.abs(recv % nx - idx % nx)) > 1
        F = kt * np.sqrt(acc * rain) * dt / np.where(far, diag,
                                                     cell)
        wet = np.nan_to_num(filled - zm).ravel() > 1e-9
        fl, Fl, wl = filled.ravel().tolist(), F.tolist(), \
            wet.tolist()
        rl, new = recv.tolist(), z.ravel().tolist()
        old, ed = z.ravel().tolist(), edge.ravel().tolist()
        # cutting: from the outlets upwards
        for c in order:
            r = rl[c]
            if r < 0 or ed[c] or wl[c]:
                continue
            zr = fl[r] if wl[r] else new[r]
            if zr < new[c]:
                f = Fl[c]
                new[c] = (new[c] + f * zr) / (1.0 + f)
        # the soil on its way down: from the top to the outlets
        load = [0.0] * len(new)
        drop = (settle * a / acc).tolist()
        for c in reversed(order):
            r = rl[c]
            q = load[c] + (old[c] - new[c])
            if q > 0 and not ed[c]:
                if wl[c]:
                    d = min(q, max(0.0, fl[c] - new[c]))
                else:
                    # not above the ground that feeds it
                    d = min(load[c] * min(1.0, drop[c]),
                            0.5 * max(0.0, old[c] - new[c])
                            + 0.05 * cell)
                new[c] += d
                q -= d
            if r >= 0:
                load[r] += q
        z = np.array(new).reshape(ny, nx)
        if dif > 0:
            m = max(1, int(math.ceil(dif * dt / (0.2 * a))))
            for _ in range(m):
                g = dif * laplace(z) / a * (dt / m)
                z = z + np.where(inner, g, 0.0)
        # upper edges go down with the ground beside them
        gone = z - start
        side = gone[near[0], near[1]]
        out = np.zeros(z.size, dtype=bool)
        out[recv[(recv >= 0) & inner.ravel()]] = True
        lift = edge & ~out.reshape(z.shape)
        z = np.where(lift, start + np.minimum(side, 0.0), z)
        t = (it + 1) * dt
        if save and (it + 1) % (n // per) == 0:
            states.append((t, np.where(ok, z, np.nan)))
        if report:
            report(t, it + 1)
    return np.where(ok, z, np.nan), states, years


# -------------------------------------------------- flood (2D)

G = 9.81
TH = 0.7


def flood(z, cell, rain_mm_h, dt_rain, t_end, infil_mm_h, n_man,
          frames, gauges=None, max_steps=200000, source=None):
    """Shallow water on a raster, local inertial scheme (Bates,
    Horritt and Fewtrell 2010).

    z: bed heights (NaN = outside, acts as a wall); rain_mm_h:
    intensity per rain step; dt_rain: length of a rain step in s;
    t_end: simulated time in s; infil_mm_h: infiltration capacity
    per cell; n_man: Manning roughness per cell; frames: output
    times in s; gauges: list of (row, col).
    -> dict with depth frames, max depth, max speed, time of the
    peak, gauge series and the water balance (m3)."""
    ok = ~np.isnan(z)
    zb = np.where(ok, z, np.nanmax(z) + 1000.0)
    ny, nx = zb.shape
    h = np.zeros((ny, nx))
    qx = np.zeros((ny, nx + 1))
    qy = np.zeros((ny + 1, nx))
    f_inf = infil_mm_h / 1000.0 / 3600.0
    n2 = n_man * n_man
    hmax = np.zeros_like(h)
    vmax = np.zeros_like(h)
    tmax = np.zeros_like(h)
    out_frames = []
    fi = 0
    frames = sorted(frames)
    gs = [[] for _ in (gauges or [])]
    a2 = cell * cell
    bal = {"rain": 0.0, "infiltrated": 0.0, "outflow": 0.0,
           "inflow": 0.0}
    vframes = []
    if source is not None:
        source = np.where(ok, source, 0.0)
    t = 0.0
    steps = 0
    while t < t_end - 1e-9 and steps < max_steps:
        steps += 1
        if steps % 20 == 0:
            show_progress(t / max(t_end, 1e-9),
                          "flood, {:.0f} of {:.0f} min".format(
                              t / 60.0, t_end / 60.0))
        hm = float(h.max())
        dt = 0.3 * cell / math.sqrt(G * max(hm, 0.01))
        dt = min(dt, 30.0, t_end - t)
        if fi < len(frames):
            dt = min(dt, max(frames[fi] - t, 1e-3))
        k = int(t // dt_rain)
        r = (rain_mm_h[k] if k < len(rain_mm_h) else 0.0) \
            / 1000.0 / 3600.0
        eta = zb + h
        # x faces (between columns)
        el, er = eta[:, :-1], eta[:, 1:]
        hf = np.maximum(el, er) - np.maximum(zb[:, :-1], zb[:, 1:])
        hf = np.maximum(hf, 0.0)
        q = qx[:, 1:-1]
        # de Almeida et al. 2012: weighted with the neighbours,
        # stops the checkerboard in deep, still water
        qs = q.copy()
        qs[:, 1:-1] = TH * q[:, 1:-1] + (1 - TH) / 2 * (
            q[:, :-2] + q[:, 2:])
        wet = hf > 1e-4
        with np.errstate(invalid="ignore", divide="ignore"):
            qn = (qs - G * hf * dt * (er - el) / cell) / (
                1.0 + G * dt * n2[:, :-1] * np.abs(q)
                / np.power(np.maximum(hf, 1e-4), 7.0 / 3.0))
        qx[:, 1:-1] = np.where(wet, qn, 0.0)
        # y faces (between rows)
        eb, et_ = eta[:-1, :], eta[1:, :]
        hf = np.maximum(eb, et_) - np.maximum(zb[:-1, :], zb[1:, :])
        hf = np.maximum(hf, 0.0)
        q = qy[1:-1, :]
        qs = q.copy()
        qs[1:-1, :] = TH * q[1:-1, :] + (1 - TH) / 2 * (
            q[:-2, :] + q[2:, :])
        wet = hf > 1e-4
        with np.errstate(invalid="ignore", divide="ignore"):
            qn = (qs - G * hf * dt * (et_ - eb) / cell) / (
                1.0 + G * dt * n2[:-1, :] * np.abs(q)
                / np.power(np.maximum(hf, 1e-4), 7.0 / 3.0))
        qy[1:-1, :] = np.where(wet, qn, 0.0)
        # open edges: water leaves at critical flow
        crit = np.where(ok, h * np.sqrt(G * h), 0.0)
        qx[:, 0] = -crit[:, 0]
        qx[:, -1] = crit[:, -1]
        qy[0, :] = -crit[0, :]
        qy[-1, :] = crit[-1, :]
        # do not take more water out of a cell than it holds
        outx = np.maximum(qx[:, 1:], 0) + np.maximum(-qx[:, :-1], 0)
        outy = np.maximum(qy[1:, :], 0) + np.maximum(-qy[:-1, :], 0)
        need = (outx + outy) * dt / cell
        with np.errstate(invalid="ignore", divide="ignore"):
            sc = np.where(need > h, h / np.maximum(need, 1e-12), 1.0)
        scx = np.ones_like(qx)
        scx[:, 1:] = np.where(qx[:, 1:] > 0, sc, 1.0)
        scx[:, :-1] = np.minimum(scx[:, :-1],
                                 np.where(qx[:, :-1] < 0, sc, 1.0))
        scy = np.ones_like(qy)
        scy[1:, :] = np.where(qy[1:, :] > 0, sc, 1.0)
        scy[:-1, :] = np.minimum(scy[:-1, :],
                                 np.where(qy[:-1, :] < 0, sc, 1.0))
        qx *= scx
        qy *= scy
        out_edge = (np.maximum(qx[:, -1], 0).sum()
                    + np.maximum(-qx[:, 0], 0).sum()
                    + np.maximum(qy[-1, :], 0).sum()
                    + np.maximum(-qy[0, :], 0).sum()) * cell * dt
        div = (qx[:, 1:] - qx[:, :-1] + qy[1:, :] - qy[:-1, :]) \
            / cell
        h = h - div * dt + np.where(ok, r * dt, 0.0)
        if source is not None:
            h = h + source * dt
            bal["inflow"] += float(source.sum()) * dt * a2
        inf = np.minimum(h, f_inf * dt)
        h = np.maximum(h - inf, 0.0)
        h[~ok] = 0.0
        bal["rain"] += r * dt * a2 * ok.sum()
        bal["infiltrated"] += float(inf.sum()) * a2
        bal["outflow"] += out_edge
        t += dt
        upd = h > hmax
        hmax = np.where(upd, h, hmax)
        tmax = np.where(upd, t, tmax)
        ux = 0.5 * (np.abs(qx[:, 1:]) + np.abs(qx[:, :-1]))
        uy = 0.5 * (np.abs(qy[1:, :]) + np.abs(qy[:-1, :]))
        with np.errstate(invalid="ignore", divide="ignore"):
            v = np.where(h > 0.05, np.hypot(ux, uy) / h, 0.0)
        vmax = np.maximum(vmax, v)
        for gi, (rr, cc) in enumerate(gauges or []):
            qq = (abs(qx[rr, cc]) + abs(qx[rr, cc + 1])
                  + abs(qy[rr, cc]) + abs(qy[rr + 1, cc])) / 2 * cell
            gs[gi].append((t, float(h[rr, cc]), qq))
        while fi < len(frames) and t >= frames[fi] - 1e-6:
            out_frames.append((frames[fi], h.copy()))
            with np.errstate(invalid="ignore", divide="ignore"):
                hv = np.maximum(h, 0.01)
                vx = np.where(h > 0.005, 0.5 * (qx[:, 1:] +
                                                qx[:, :-1]) / hv, 0)
                vy = np.where(h > 0.005, 0.5 * (qy[1:, :] +
                                                qy[:-1, :]) / hv, 0)
            vframes.append((vx.astype(np.float32),
                            vy.astype(np.float32)))
            fi += 1
    bal["stored"] = float(h.sum()) * a2
    bal["complete"] = t >= t_end - 1e-6
    return {"frames": out_frames, "vframes": vframes,
            "hmax": hmax, "vmax": vmax,
            "tmax": tmax, "gauges": gs, "balance": bal,
            "steps": steps, "t": t}
