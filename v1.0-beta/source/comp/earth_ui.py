
# ================================================ in the model
# Working in the Rhino viewport: a point prompt gives the mouse,
# the terrain is drawn as chunks (only changed ones are made
# again), a small window holds tool, sizes and undo.

GREY = (205, 203, 198)
CUT_C = (238, 196, 52)           # yellow: taken away
FILL_C = (208, 62, 48)           # red: new
TIPS = {
    "raise": "adds ground, 'height' with one pass",
    "dig": "takes ground away, 'height' with one pass",
    "level": "brings the ground to one height: 'level', or "
             "the height where the stroke starts",
    "smooth": "evens out bumps, an even slope stays",
}


def ui_later(fn):
    """Runs fn after this solution, on the UI thread."""
    try:
        import clr
        clr.AddReference("Eto")
    except Exception:
        pass
    import Eto.Forms as ef
    ef.Application.Instance.AsyncInvoke(System.Action(fn))


def say_line(text):
    try:
        Rhino.RhinoApp.WriteLine("MURMELI Earthworks: " + text)
    except Exception:
        pass


class EarthSession(object):
    """One session: from the button to Done or Discard."""

    def __init__(self, mesh, own, opt, done, cloud=None):
        self.m = mesh
        self.cloud = cloud       # points to draw, or None
        self.clouds = [None] * mesh.nc
        self.opt = opt           # b, r, h, s, z, contours
        self.done_fn = done      # called with strokes or None
        self.strokes = []
        self.back = []           # heights before each stroke
        self.redo = []
        for st in own:
            self.add(st)
        self.cur = None
        self.last = None
        self.keep = []
        self.dirty = set(range(mesh.nc))
        self.parts = [None] * mesh.nc
        self.lines = [None] * mesh.nc
        self.finish = False
        self.discard = False
        self.hover = None
        self.shift = False
        self.t_draw = 0.0
        self.form = None
        self.hooks = False
        self.unit = m_per_unit()

    # ------------------------------------------------- strokes

    def add(self, st):
        keep = []
        ids = self.m.draw(st, keep)
        self.strokes.append(st)
        self.back.append(first_heights(keep))
        return self.m.update(ids)

    def undo(self):
        if self.cur is not None or not self.strokes:
            return
        self.redo.append(self.strokes.pop())
        ids, z = self.back.pop()
        self.m.put(ids, z)
        self.dirty.update(self.m.update(ids))
        self.changed()

    def redo_one(self):
        if self.cur is not None or not self.redo:
            return
        self.dirty.update(self.add(self.redo.pop()))
        self.changed()

    def begin(self, p, smooth):
        o = self.opt
        b = "smooth" if smooth else o["b"]
        z = None
        if b == "level":
            z = o["z"] if o["z"] is not None else p[2]
            z = round(z, 4)
        self.cur = new_stroke(b, o["r"], o["h"], o["s"], z)
        self.keep = []
        self.last = None
        self.move(p)

    def move(self, p):
        """Dabs at even steps from the last one to p."""
        st = self.cur
        q = np.array(p[:2], float)
        if self.last is None:
            new = [q]
        else:
            v = q - self.last
            L = float(np.hypot(*v))
            s = STEP * st["r"]
            n = min(int(L / s), 2000)
            new = [self.last + v * (s * k / L)
                   for k in range(1, n + 1)]
        for a in new:
            x, y = round(float(a[0]), 3), round(float(a[1]), 3)
            st["p"].append((x, y))
            ids = self.m.dab(st, x, y, 1.0, self.keep)
            self.dirty.update(self.m.update(ids))
            self.last = a

    def end(self):
        st, self.cur = self.cur, None
        if st is None:
            return
        if len(st["p"]) == 1:
            # a click counts as a full pass
            ids, z = first_heights(self.keep)
            self.m.put(ids, z)
            self.keep = []
            self.m.update(self.m.draw(st, self.keep))
        ids, z = first_heights(self.keep)
        if ids.size:
            self.strokes.append(st)
            self.back.append((ids, z))
            self.redo = []
        self.keep = []
        self.changed()

    # ------------------------------------------------- display

    def pointed(self):
        """True while the points are drawn, not the surface."""
        return self.cloud is not None and \
            self.opt.get("points", True)

    def make_parts(self, i):
        """Rhino meshes of chunk i: ground, cut and fill."""
        m = self.m
        v, loc = m.part[i]
        pts = np_to_net(m.P[v] + m.org, rg.Point3d)
        nor = np_to_net(m.normals(v).astype(np.float32),
                        rg.Vector3f)
        dz = (m.P[v, 2] - m.z0[v])[loc].mean(1) * self.unit
        kind = np.where(dz > 0.01, 2, np.where(dz < -0.01, 1, 0))
        if not self.opt.get("tint", True):
            kind[:] = 0
        out = []
        for k in range(3):
            f = loc[kind == k]
            if f.shape[0] == 0 or (k == 0 and self.pointed()):
                continue
            g = rg.Mesh()
            g.Vertices.UseDoublePrecisionVertices = True
            g.Vertices.AddVertices(pts)
            f4 = np.column_stack([f, f[:, 2]]).astype(np.int32)
            g.Faces.AddFaces(np_to_net(f4, rg.MeshFace))
            try:
                g.Normals.SetNormals(nor)
            except Exception:
                g.Normals.ComputeNormals()
            out.append((k, g))
        self.parts[i] = out
        self.clouds[i] = None
        if self.pointed():
            q = self.cloud.points(m, i)
            if len(q):
                self.clouds[i] = make_cloud(q, self.cloud.col[i])
        c = self.opt["contours"]
        self.lines[i] = None
        if c > 0:
            seg = m.contour_lines(i, c)
            if len(seg):
                self.lines[i] = np_to_net(
                    seg.reshape(-1, 6).copy(), rg.Line)

    def refresh(self, view=None, force=False):
        """New meshes for the changed chunks, at most about 25
        times a second."""
        now = time.time()
        if not force and now - self.t_draw < 0.04:
            return
        for i in sorted(self.dirty):
            self.make_parts(i)
        self.dirty.clear()
        self.show_numbers()
        d = doc()
        if view is not None:
            view.Redraw()
        elif d:
            d.Views.Redraw()
        self.t_draw = time.time()

    def changed(self):
        self.refresh(None, True)

    def hook(self, on):
        """Draw handlers of Rhino's display, on or off."""
        if on == self.hooks:
            return
        P = Rhino.Display.DisplayPipeline
        if on:
            col = lambda c: sd.Color.FromArgb(255, *c)
            self.mats = [Rhino.Display.DisplayMaterial(col(c))
                         for c in (GREY, CUT_C, FILL_C)]
            self.ink = col((70, 66, 60))
            self.h1, self.h2 = self.on_box, self.on_draw
            P.CalculateBoundingBox += self.h1
            P.PostDrawObjects += self.h2
        else:
            P.CalculateBoundingBox -= self.h1
            P.PostDrawObjects -= self.h2
        self.hooks = on

    def on_box(self, s, e):
        try:
            m = self.m
            a = m.lo.min(0) + m.org
            b = m.hi.max(0) + m.org
            e.IncludeBoundingBox(rg.BoundingBox(
                rg.Point3d(*[float(v) for v in a]),
                rg.Point3d(*[float(v) for v in b])))
        except Exception:
            pass

    def on_draw(self, s, e):
        try:
            for p in self.parts:
                for k, g in p or ():
                    e.Display.DrawMeshShaded(g, self.mats[k])
            for c in self.clouds:
                if c is not None:
                    e.Display.DrawPointCloud(c, 2)
            for ln in self.lines:
                if ln is not None:
                    e.Display.DrawLines(ln, self.ink, 1)
        except Exception as ex:
            self.parts = [None] * self.m.nc
            self.clouds = [None] * self.m.nc
            say_line("drawing stopped: {}".format(ex))

    # --------------------------------------------------- mouse

    def under(self, vp, x, y):
        """Terrain point under the window point x, y."""
        r = vp.GetFrustumLine(float(x), float(y))
        ln = r[1] if isinstance(r, tuple) else r
        a = np.array([ln.From.X, ln.From.Y, ln.From.Z])
        b = np.array([ln.To.X, ln.To.Y, ln.To.Z])
        c = vp.CameraDirection
        if (b - a) @ np.array([c.X, c.Y, c.Z]) < 0:
            a, b = b, a
        return self.m.hit(a, b - a)

    def on_down(self, s, e):
        try:
            if not e.LeftButtonDown or self.cur is not None:
                return
            w = e.WindowPoint
            p = self.under(e.Viewport, w.X, w.Y)
            if p is not None:
                self.begin(p, e.ShiftKeyDown)
                self.refresh(e.Viewport.ParentView)
        except Exception as ex:
            say_line("{}".format(ex))

    def on_move(self, s, e):
        try:
            w = e.WindowPoint
            p = self.under(e.Viewport, w.X, w.Y)
            self.hover = p
            self.shift = bool(e.ShiftKeyDown)
            if p is None or not e.LeftButtonDown:
                return
            if self.cur is None:
                self.begin(p, e.ShiftKeyDown)
            else:
                self.move(p)
            self.refresh(e.Viewport.ParentView)
        except Exception as ex:
            say_line("{}".format(ex))

    def on_cursor(self, s, e):
        """Circle of the tool at the mouse."""
        try:
            p = self.hover
            if p is None:
                return
            c = rg.Point3d(*[float(v) for v in p])
            b = "smooth" if self.shift else self.opt["b"]
            col = {"raise": FILL_C, "dig": CUT_C}.get(
                b, (30, 30, 30))
            col = sd.Color.FromArgb(255, *col)
            r = self.opt["r"]
            e.Display.DrawCircle(rg.Circle(c, r), col, 2)
            core = r * (1.0 - self.opt["s"])
            if core > 0.05 * r:
                e.Display.DrawCircle(rg.Circle(c, core), col, 1)
        except Exception:
            pass

    def ask(self):
        """One round of the prompt: a stroke, a word or a
        number. -> False when the work is over."""
        gp = Rhino.Input.Custom.GetPoint()
        gp.SetCommandPrompt(
            "Earthworks: drag over the terrain, Shift = smooth, "
            "number = radius, Enter when done")
        for f in (lambda: gp.PermitObjectSnap(False),
                  lambda: gp.PermitOrthoSnap(False),
                  lambda: gp.PermitElevatorMode(0),
                  lambda: gp.PermitTabMode(False),
                  lambda: gp.PermitConstraintOptions(False),
                  lambda: gp.AcceptCustomMessage(True)):
            try:
                f()
            except Exception:
                pass
        gp.AcceptNothing(True)
        gp.AcceptNumber(True, False)
        words = ["Raise", "Dig", "Level", "Smooth", "Undo",
                 "Redo", "Done"]
        num = {gp.AddOption(w): w for w in words}
        gp.MouseDown += self.on_down
        gp.MouseMove += self.on_move
        gp.DynamicDraw += self.on_cursor
        R = Rhino.Input.GetResult
        res = gp.Get(True)       # until the button is released
        if self.finish:
            self.end()
            return False
        if res == R.Point:
            if self.cur is None:
                try:             # no mouse events came
                    w = gp.Point2d()
                    p = self.under(gp.View().ActiveViewport,
                                   w.X, w.Y)
                    if p is not None:
                        self.begin(p, False)
                except Exception:
                    pass
            self.end()
            return True
        self.end()
        if res == R.Number:
            self.set("r", abs(float(gp.Number())) or None)
            return True
        if res == R.Option:
            w = num.get(gp.OptionIndex(), "")
            if w == "Undo":
                self.undo()
            elif w == "Redo":
                self.redo_one()
            elif w.lower() in TOOLS:
                self.set("b", w.lower())
            return w != "Done"
        return res == R.CustomMessage

    # ------------------------------------------------- session

    def run(self):
        """Blocks (with Rhino alive) until the work is over."""
        put_back = lambda: None
        error_text = None
        try:
            put_back = self.clear_view()
            self.hook(True)
            try:
                self.window()
            except Exception as ex:
                self.form = None
                say_line("no window ({}); use the command "
                         "line".format(ex))
            self.changed()
            while self.ask():
                pass
        except Exception as ex:
            error_text = "{}: {}".format(type(ex).__name__, ex)
            say_line(error_text)
        self.finish = True
        for f in (self.end, lambda: self.hook(False), put_back,
                  self.close):
            try:
                f()
            except Exception as ex:
                say_line("{}".format(ex))
        self.done_fn(None if self.discard else self.strokes,
                     error_text)
        d = doc()
        if d:
            d.Views.Redraw()

    def clear_view(self):
        """The terrain itself and the Grasshopper preview would
        cover the worked one: off until the work is over."""
        d = doc()
        ids, old = [], None
        gd = None
        m = self.m
        box = rg.BoundingBox(
            rg.Point3d(*[float(v) for v in m.lo.min(0) + m.org]),
            rg.Point3d(*[float(v) for v in m.hi.max(0) + m.org]))
        if d:
            kinds = (rg.Mesh, rg.Brep, rg.Surface, rg.Extrusion,
                     rg.SubD)
            if self.cloud is not None:
                kinds += (rg.PointCloud,)
            for o in list(d.Objects):
                try:
                    if o.Visible and isinstance(
                            o.Geometry, kinds) and overlap(
                            box, o.Geometry.GetBoundingBox(
                                False)) > 0.8 \
                            and d.Objects.Hide(o.Id, True):
                        ids.append(o.Id)
                except Exception:
                    continue
        try:
            gd = COMP.OnPingDocument()
            if gd is not None:
                import Grasshopper
                old = gd.PreviewMode
                gd.PreviewMode = \
                    Grasshopper.Kernel.GH_PreviewMode.Disabled
        except Exception:
            gd = None

        def put_back():
            for i in ids:
                d.Objects.Show(i, True)
            if gd is not None:
                gd.PreviewMode = old
        return put_back

    # -------------------------------------------------- window

    def set(self, key, value):
        """A setting from the command line or the window."""
        if value is None:
            return
        self.opt[key] = value
        self.sync()

    def window(self):
        import Eto.Drawing as ed
        import Eto.Forms as ef
        f = ef.Form()
        f.Title = "MURMELI Earthworks"
        f.Resizable = False
        f.Maximizable = f.Minimizable = False
        f.Topmost = True
        o, m = self.opt, self.m
        self.busy = True

        def stack(items, across):
            s = ef.StackLayout()
            s.Spacing = 6
            if across:
                s.Orientation = ef.Orientation.Horizontal
                s.VerticalContentAlignment = \
                    ef.VerticalAlignment.Center
            else:
                s.HorizontalContentAlignment = \
                    ef.HorizontalAlignment.Stretch
            for c in items:
                s.Items.Add(ef.StackLayoutItem(c, across and
                            isinstance(c, ef.Slider)))
            return s

        def label(t, w=0):
            a = ef.Label()
            a.Text = t
            if w:
                a.Width = w
            return a

        def press(t, tip, fn):
            b = ef.Button()
            b.Text = t
            b.ToolTip = tip
            b.Click += lambda s, e: fn()
            return b

        rows = []
        # ---- tool
        self.w_b = {}
        first = None
        bs = []
        for b in TOOLS:
            q = ef.RadioButton(first) if first is not None \
                else ef.RadioButton()
            first = first or q
            q.Text = b.capitalize()
            q.ToolTip = TIPS[b]

            def pick(s, e, b=b, q=q):
                if q.Checked and not self.busy:
                    self.opt["b"] = b
            q.CheckedChanged += pick
            self.w_b[b] = q
            bs.append(q)
        rows.append(stack(bs, True))

        # ---- numbers with sliders
        big = float(m.size.max())
        self.w_n = {}

        def number(key, name, tip, lo, hi, log):
            sl = ef.Slider()
            sl.MinValue, sl.MaxValue = 0, 200
            sl.Width = 170
            ns = ef.NumericStepper()
            ns.DecimalPlaces = 2
            ns.MinValue = 0.0
            ns.Width = 90
            lb = label(name, 60)
            for c in (sl, ns, lb):
                c.ToolTip = tip
            if log:
                to = lambda v: 200 * math.log(
                    max(v, lo) / lo) / math.log(hi / lo)
                fr = lambda i: lo * (hi / lo) ** (i / 200.0)
            else:
                to = lambda v: 200 * (v - lo) / (hi - lo)
                fr = lambda i: lo + (hi - lo) * i / 200.0

            def slid(s, e):
                if not self.busy:
                    self.set(key, round(fr(sl.Value), 2))

            def typed(s, e):
                if not self.busy and ns.Value > 0:
                    self.set(key, float(ns.Value))
            sl.ValueChanged += slid
            ns.ValueChanged += typed
            self.w_n[key] = (sl, ns, to)
            rows.append(stack([lb, sl, ns], True))

        lo = max(2.0 * m.edge, big / 2000.0)
        number("r", "Radius", "Radius of the tool in model "
               "units. Also: type a number in Rhino.",
               lo, max(big / 2.0, 4 * lo), True)
        number("h", "Height", "What one pass of Raise or Dig "
               "adds or takes in the middle, in model units.",
               0.05 / self.unit, 20.0 / self.unit, True)
        number("s", "Soft", "Edge of the tool: 0 = a flat top "
               "with steep sides, 1 = round.", 0.02, 1.0, False)

        # ---- level and contours
        self.w_z = ef.TextBox()
        self.w_z.Width = 90
        self.w_z.PlaceholderText = "stroke start"
        self.w_z.ToolTip = "Height for the tool Level. Empty " \
            "= the height where the stroke starts."

        def lev(s, e):
            if self.busy:
                return
            t = (self.w_z.Text or "").strip().replace("'", "")
            try:
                self.opt["z"] = float(t.replace(",", ".")) \
                    if t else None
            except ValueError:
                pass
        self.w_z.TextChanged += lev
        self.w_c = ef.NumericStepper()
        self.w_c.DecimalPlaces = 2
        self.w_c.MinValue = 0.0
        self.w_c.Width = 90
        self.w_c.ToolTip = "Distance of the contour lines while " \
            "you work, 0 = none."

        def cont(s, e):
            if self.busy:
                return
            c = float(self.w_c.Value)
            span = float(m.hi[:, 2].max() - m.lo[:, 2].min())
            if c > 0 and span / c > 400:
                c = 0.0          # far too many lines
            self.opt["contours"] = c
            self.dirty.update(range(m.nc))
            self.changed()
        self.w_c.ValueChanged += cont
        rows.append(stack([label("Level", 60), self.w_z,
                           label("Contours"), self.w_c], True))
        tint = ef.CheckBox()
        tint.Text = "show cut (yellow) and fill (red)"
        tint.Checked = o.get("tint", True)

        def tinted(s, e):
            self.opt["tint"] = bool(tint.Checked)
            self.dirty.update(range(m.nc))
            self.changed()
        tint.CheckedChanged += tinted
        rows.append(tint)
        if self.cloud is not None:
            pts = ef.CheckBox()
            pts.Text = "show the points, not the surface"
            pts.Checked = o.get("points", True)

            def pointed(s, e):
                self.opt["points"] = bool(pts.Checked)
                self.dirty.update(range(m.nc))
                self.changed()
            pts.CheckedChanged += pointed
            rows.append(pts)

        # ---- result and buttons
        self.w_i = label("")
        rows.append(self.w_i)
        rows.append(stack([
            press("Undo", "takes back the last stroke",
                  self.undo),
            press("Redo", "brings it back", self.redo_one),
            press("Discard", "ends without this session's "
                  "strokes", lambda: self.leave(True)),
            press("Done", "ends and sends the terrain on",
                  lambda: self.leave(False))], True))
        body = stack(rows, False)
        body.Padding = ed.Padding(12)
        f.Content = body
        try:
            f.Owner = Rhino.UI.RhinoEtoApp.MainWindow
        except Exception:
            pass

        def closed(s, e):
            self.form = None
            self.leave(False)
        f.Closed += closed
        self.form = f
        self.sync()
        f.Show()

    def sync(self):
        """Shows the settings in the window."""
        if self.form is None:
            return
        self.busy = True
        try:
            o = self.opt
            for b, q in self.w_b.items():
                q.Checked = b == o["b"]
            for k, (sl, ns, to) in self.w_n.items():
                sl.Value = int(round(min(200, max(0, to(o[k])))))
                if abs(ns.Value - o[k]) > 0.004:
                    ns.Value = float(o[k])
            t = "" if o["z"] is None else "{:g}".format(
                round(o["z"], 3))
            if self.w_z.Text != t:
                self.w_z.Text = t
            self.w_c.Value = float(o["contours"])
            self.show_numbers()
        finally:
            self.busy = False

    def show_numbers(self):
        if self.form is None:
            return
        m, s3 = self.m, self.unit ** 3
        cut = max(0.0, m.cut * s3)
        fill = max(0.0, m.fill * s3)
        t = "cut {:,.1f} m3   fill {:,.1f} m3   net {:+,.1f} m3" \
            "\n{} stroke(s)".format(cut, fill, fill - cut,
                                    len(self.strokes))
        if self.opt["r"] < 2.5 * m.edge:
            t += ", mesh too coarse for this radius ({:.2g})" \
                .format(m.edge)
        self.w_i.Text = t

    def leave(self, discard):
        """Done, Discard or the window closed: ends the
        prompt."""
        if self.finish:
            return
        self.finish = True
        self.discard = discard
        try:
            Rhino.Input.Custom.GetBaseClass.PostCustomMessage(
                "murmeli")
        except Exception:
            Rhino.RhinoApp.SendKeystrokes("", True)

    def close(self):
        f, self.form = self.form, None
        if f is not None:
            f.Close()
