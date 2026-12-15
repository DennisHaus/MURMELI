"""The MURMELI panel: one section per ribbon panel, one form per
tool, generated from the component headers (tools_data)."""

import base64

import clr
import System
import Rhino
import Eto.Drawing as ed
import Eto.Forms as ef

from . import tools_data as data
from .runner import RUNNER, flatten

# what each kind of input accepts from 'last result'
ACCEPTS = {
    "geometry": ("mesh", "cloud", "geometry", "curve"),
    "curve": ("curve",),
    "point": ("point",),
    "file": ("text",),
    "numbers": ("number",),
}
NONE_CHOICE = "or use an output of an earlier run ..."


# =================================================== helpers

def dark_mode():
    try:
        return bool(Rhino.Runtime.HostUtils.RunningInDarkMode)
    except Exception:
        return False


def bitmap(b64):
    raw = base64.b64decode(b64)
    arr = System.Array[System.Byte](bytearray(raw))
    return ed.Bitmap(System.IO.MemoryStream(arr))


def hstack(items, spacing=4):
    """items: list of (control, expand)."""
    s = ef.StackLayout()
    s.Orientation = ef.Orientation.Horizontal
    s.VerticalContentAlignment = ef.VerticalAlignment.Center
    s.Spacing = spacing
    for c, expand in items:
        s.Items.Add(ef.StackLayoutItem(c, expand))
    return s


def vstack(controls, spacing=6, padding=0):
    s = ef.StackLayout()
    s.Orientation = ef.Orientation.Vertical
    s.HorizontalContentAlignment = ef.HorizontalAlignment.Stretch
    s.Spacing = spacing
    s.Padding = ed.Padding(padding)
    for c in controls:
        s.Items.Add(ef.StackLayoutItem(c, False))
    return s


def label(text, tip="", bold=False):
    lab = ef.Label()
    lab.Text = text
    lab.ToolTip = tip
    lab.VerticalAlignment = ef.VerticalAlignment.Center
    if bold:
        try:
            lab.Font = ed.SystemFonts.Bold()
        except Exception:
            pass
    return lab


def field(lab, control, width=78):
    """Label column of fixed width, control filling the rest."""
    lab.Width = width
    return hstack([(lab, False), (control, True)], 6)


def button(text, tip, handler):
    b = ef.Button()
    b.Text = text
    b.ToolTip = tip
    b.Click += handler
    return b


def parse_number(text, cast):
    t = text.strip().replace("'", "")
    if "," in t and "." not in t:
        t = t.replace(",", ".")
    return cast(float(t)) if cast is int else cast(t)


def parse_numbers(text, cast):
    parts = [p for p in text.replace(";", " ").replace(",", " ")
             .split() if p]
    return [parse_number(p, cast) for p in parts]


def parse_points(text):
    pts = []
    for chunk in text.split(";"):
        nums = [p for p in chunk.replace(",", " ").split() if p]
        if not nums:
            continue
        v = [float(x) for x in nums]
        if len(v) == 2:
            v.append(0.0)
        if len(v) != 3:
            raise ValueError("a point needs x, y (and z)")
        pts.append(Rhino.Geometry.Point3d(v[0], v[1], v[2]))
    return pts


def point_text(pts):
    return "; ".join("{:.3f}, {:.3f}, {:.3f}".format(p.X, p.Y, p.Z)
                     for p in pts)


def object_filter(kind):
    OT = Rhino.DocObjects.ObjectType
    if kind == "curve":
        members = [OT.Curve]
    else:
        members = [OT.Mesh, OT.Brep, OT.Extrusion, OT.SubD,
                   OT.PointSet, OT.Point, OT.Surface, OT.Curve]
    try:
        val = members[0]
        for m in members[1:]:
            val = val | m
        return val
    except Exception:
        n = 0
        for m in members:
            n |= System.Convert.ToInt32(m)
        return System.Enum.ToObject(clr.GetClrType(OT), n)


def pick_objects(prompt, kind, multi):
    go = Rhino.Input.Custom.GetObject()
    go.SetCommandPrompt(prompt)
    go.GeometryFilter = object_filter(kind)
    go.EnablePreSelect(True, True)
    go.SubObjectSelect = False
    go.GroupSelect = True
    if multi:
        go.GetMultiple(1, 0)
    else:
        go.Get()
    if go.CommandResult() != Rhino.Commands.Result.Success:
        return None
    ids = [go.Object(i).ObjectId for i in range(go.ObjectCount)]
    doc = Rhino.RhinoDoc.ActiveDoc
    if doc is not None:
        doc.Objects.UnselectAll()
        doc.Views.Redraw()
    return ids


def pick_points(prompt, multi):
    pts = []
    while True:
        gp = Rhino.Input.Custom.GetPoint()
        gp.SetCommandPrompt(prompt + (" (Enter when done)"
                                      if multi and pts else ""))
        gp.AcceptNothing(bool(pts))
        gp.Get()
        if gp.CommandResult() != Rhino.Commands.Result.Success:
            break
        if gp.Result() == Rhino.Input.GetResult.Nothing:
            break
        pts.append(gp.Point())
        if not multi:
            break
    return pts


# =============================================== input rows

class InputRow(object):
    """One input of a tool: the control and how to read it."""

    def __init__(self, tool_id, spec, state, view):
        self.tool_id = tool_id
        self.spec = spec
        self.state = state
        self.view = view
        self.kind = spec["kind"]
        self.name = spec["name"]
        self.result_dd = None
        self.result_keys = []
        self.status = None
        self.control = self.build()

    # ------------------------------------------------ build

    def build(self):
        k = self.kind
        st = self.state
        sp = self.spec
        if k == "switch":
            cb = ef.CheckBox()
            cb.Checked = st.get("checked", bool(sp["default"]))
            cb.CheckedChanged += self.on_check
            self.box = cb
            return cb
        if k == "choice":
            dd = ef.DropDown()
            for num, text in sp["options"]:
                dd.Items.Add("{} {}".format(num, text))
            nums = [n for n, _ in sp["options"]]
            d = sp["default"]
            idx = nums.index(d) if d in nums else 0
            dd.SelectedIndex = st.get("index", idx)
            dd.SelectedIndexChanged += self.on_index
            self.box = dd
            return dd
        tb = ef.TextBox()
        tb.Text = st.get("text", self.default_text())
        tb.PlaceholderText = self.placeholder()
        tb.TextChanged += self.on_text
        self.box = tb
        parts = [(tb, True)]
        if k == "folder":
            parts.append((button("...", "choose a folder",
                                 self.on_folder), False))
        elif k == "file":
            parts.append((button("...", "choose file(s)",
                                 self.on_file), False))
        elif k in ("point", "plane"):
            parts.append((button("Pick", "pick in the model",
                                 self.on_pick_point), False))
        elif k in ("geometry", "curve"):
            tb.ReadOnly = True
            tb.Text = self.pick_text()
            parts.append((button("Pick", "select in the model",
                                 self.on_pick), False))
            parts.append((button("x", "clear", self.on_clear),
                          False))
        row = [hstack(parts)]
        if k in ACCEPTS:
            dd = ef.DropDown()
            dd.SelectedIndexChanged += self.on_result
            self.result_dd = dd
            self.fill_choices()
            row.append(dd)
        return row[0] if len(row) == 1 else vstack(row, 2)

    def default_text(self):
        d = self.spec["default"]
        if d is None or isinstance(d, bool):
            return ""
        if self.kind in ("int", "float", "text"):
            return str(d)
        return ""

    def placeholder(self):
        if self.kind in ("geometry", "curve"):
            return "nothing picked"
        if self.kind == "point":
            return "x, y, z" + ("; ..." if self.spec["list"] else "")
        if self.kind == "plane":
            return "origin x, y, z (World XY)"
        if self.kind == "text" and self.spec["list"]:
            return "several: separate with ;"
        if self.kind == "numbers":
            return "values, separated by commas"
        if self.kind in ("file", "folder"):
            return "path"
        return "default"

    def pick_text(self):
        if self.state.get("result"):
            return "result"
        ids = self.state.get("ids") or []
        if not ids:
            return ""
        return "{} object(s) picked".format(len(ids))

    # ----------------------------------------------- events

    def on_check(self, s, e):
        self.state["checked"] = bool(self.box.Checked)

    def on_index(self, s, e):
        self.state["index"] = self.box.SelectedIndex

    def on_text(self, s, e):
        if self.kind not in ("geometry", "curve"):
            self.state["text"] = self.box.Text
            if self.result_dd is not None and \
                    self.state.get("result") and \
                    not self.state.get("filling"):
                self.state["result"] = None
                self.result_dd.SelectedIndex = 0

    def on_folder(self, s, e):
        dlg = ef.SelectFolderDialog()
        dlg.Title = self.name
        if dlg.ShowDialog(self.view.control) == ef.DialogResult.Ok:
            self.box.Text = dlg.Directory

    def on_file(self, s, e):
        dlg = ef.OpenFileDialog()
        dlg.MultiSelect = bool(self.spec["list"])
        exts = self.spec.get("exts") or []
        if exts:
            dlg.Filters.Add(ef.FileFilter(
                " ".join(exts), System.Array[System.String](exts)))
        if dlg.ShowDialog(self.view.control) == ef.DialogResult.Ok:
            names = list(dlg.Filenames) if dlg.MultiSelect \
                else [dlg.FileName]
            self.box.Text = "; ".join(names)

    def on_pick_point(self, s, e):
        pts = pick_points("Point for '{}'".format(self.name),
                          self.spec["list"])
        if pts:
            self.box.Text = point_text(pts)

    def on_pick(self, s, e):
        ids = pick_objects("Select '{}' ({})".format(
            self.name, self.spec["text"][:40]), self.kind,
            self.spec["list"])
        if ids is None:
            return
        self.state["ids"] = ids
        self.state["result"] = None
        if self.result_dd is not None:
            self.result_dd.SelectedIndex = 0
        self.box.Text = self.pick_text()

    def on_clear(self, s, e):
        self.state["ids"] = []
        self.state["result"] = None
        if self.result_dd is not None:
            self.result_dd.SelectedIndex = 0
        self.box.Text = ""

    def on_result(self, s, e):
        if self.state.get("filling"):
            return
        i = self.result_dd.SelectedIndex
        key = self.result_keys[i - 1] if i > 0 else None
        self.state["result"] = key
        if key and self.kind in ("geometry", "curve"):
            self.box.Text = self.pick_text()

    def fill_choices(self):
        dd = self.result_dd
        if dd is None:
            return
        self.state["filling"] = True
        try:
            items = RUNNER.choices(ACCEPTS[self.kind])
            items = [(k, r) for k, r in items
                     if not k.startswith(self.tool_id + "/")]
            self.result_keys = [k for k, _ in items]
            dd.Items.Clear()
            dd.Items.Add(NONE_CHOICE)
            for _, r in items:
                dd.Items.Add(r["label"])
            cur = self.state.get("result")
            if cur in self.result_keys:
                dd.SelectedIndex = self.result_keys.index(cur) + 1
            else:
                if cur:
                    self.state["result"] = None
                dd.SelectedIndex = 0
            dd.Visible = bool(items)
            if self.kind in ("geometry", "curve"):
                self.box.Text = self.pick_text()
        finally:
            self.state["filling"] = False

    # ------------------------------------------------ value

    def value(self):
        """Value as Grasshopper would pass it: a list for list
        inputs, a single value or None otherwise."""
        k = self.kind
        sp = self.spec
        key = self.state.get("result")
        if key and key in RUNNER.results:
            v = RUNNER.results[key]["value"]
            items = flatten(v)
            items = [x.Duplicate() if hasattr(x, "Duplicate")
                     else x for x in items]
            return items if sp["list"] else (
                items[0] if items else None)
        if k == "switch":
            return bool(self.box.Checked)
        if k == "choice":
            return sp["options"][self.box.SelectedIndex][0]
        if k in ("geometry", "curve"):
            doc = Rhino.RhinoDoc.ActiveDoc
            geo = []
            for oid in self.state.get("ids") or []:
                obj = doc.Objects.FindId(oid) if doc else None
                if obj is not None:
                    geo.append(obj.Geometry.Duplicate())
            if sp["list"]:
                return geo
            return geo[0] if geo else None
        text = (self.box.Text or "").strip()
        try:
            if k == "point":
                pts = parse_points(text)
                return pts if sp["list"] else (
                    pts[0] if pts else None)
            if k == "plane":
                pts = parse_points(text)
                if not pts:
                    return None
                return Rhino.Geometry.Plane(
                    pts[0], Rhino.Geometry.Vector3d.ZAxis)
            if k == "numbers":
                cast = int if sp["type"] == "int" else float
                return parse_numbers(text, cast)
            if k in ("int", "float"):
                if not text:
                    return None
                return parse_number(text, int if k == "int"
                                    else float)
        except ValueError:
            raise ValueError("'{}': {} is not valid".format(
                self.name, text))
        if k == "file":
            paths = [p.strip() for p in text.split(";")
                     if p.strip()]
            return paths if sp["list"] else (
                paths[0] if paths else None)
        if sp["list"]:
            return [t.strip() for t in text.split(";") if t.strip()]
        return text or None


# ================================================ tool form

class ToolView(object):
    def __init__(self, tool_id, view):
        self.tool_id = tool_id
        self.view = view
        self.spec = data.TOOLS[tool_id]
        st = RUNNER.settings.setdefault(tool_id, {})
        self.values = st.setdefault("values", {})
        RUNNER.bake_names(tool_id)
        self.rows = []
        self.info = None
        self.control = self.build()

    def build(self):
        sp = self.spec
        exp = ef.Expander()
        icon = ef.ImageView()
        try:
            icons = data.ICON_W if dark_mode() else data.ICON
            icon.Image = bitmap("".join(icons[self.tool_id]))
        except Exception:
            pass
        icon.Size = ed.Size(24, 24)
        head = hstack([(icon, False),
                       (label(sp["name"], sp["summary"]), True)], 6)
        head.ToolTip = sp["summary"]
        exp.Header = head
        exp.Expanded = False
        exp.Content = label("")
        self.exp = exp
        # the form is made when the tool is first opened: with
        # all tools, building every form at once is slow
        exp.ExpandedChanged += self.on_expand
        return exp

    def on_expand(self, s, e):
        if self.exp.Expanded and self.info is None:
            try:
                self.exp.Content = self.build_form()
            except Exception as ex:
                import traceback
                box = ef.TextArea()
                box.ReadOnly = True
                box.Wrap = True
                box.Text = "Form not built:\n" + \
                    traceback.format_exc()
                self.exp.Content = box
                self.info = box

    def build_form(self):
        sp = self.spec
        rows = []
        actions = []
        for d in sp["inputs"]:
            if d["kind"] == "button":
                actions.append(d)
                continue
            row = InputRow(self.tool_id, d,
                           self.values.setdefault(d["name"], {}),
                           self.view)
            self.rows.append(row)
            row.control.ToolTip = d["tip"]
            rows.append(field(label(d["name"], d["tip"]),
                              row.control))

        btns = [(button("Run", "run '{}'".format(sp["name"]),
                        self.on_run), True)]
        for d in actions:
            btns.append((button(d["label"], d["tip"],
                                self.make_action(d["name"])),
                         False))
        rows.append(hstack(btns))

        st = RUNNER.settings[self.tool_id]
        rep = ef.CheckBox()
        rep.Text = "replace the previous result"
        rep.Checked = st.setdefault("replace", True)
        rep.CheckedChanged += lambda s, e: st.__setitem__(
            "replace", bool(rep.Checked))
        self.rep = rep
        rows.append(rep)

        outs = [d for d in sp["outputs"] if d["name"] != "info"]
        if outs:
            lines = []
            cells = []
            for d in outs:
                cb = ef.CheckBox()
                cb.Text = d["name"]
                cb.ToolTip = d["tip"]
                cb.Checked = st["bake"].get(d["name"], d["bake"])
                cb.CheckedChanged += self.make_bake(d["name"], cb)
                cells.append(cb)
            for i in range(0, len(cells), 3):
                lines.append(hstack([(c, False)
                                     for c in cells[i:i + 3]], 10))
            rows.append(field(label(
                "add", "outputs added to the model on the layers "
                "MURMELI::{}::<output>".format(sp["name"])),
                vstack(lines, 2)))

        info = ef.TextArea()
        info.ReadOnly = True
        info.Wrap = True
        info.Height = 96
        info.Text = st.get("info", "")
        self.info = info
        rows.append(info)
        form = vstack(rows, 4)
        form.Padding = ed.Padding(4, 6, 0, 10)
        return form

    def make_bake(self, name, cb):
        def handler(s, e):
            RUNNER.settings[self.tool_id]["bake"][name] = \
                bool(cb.Checked)
        return handler

    def make_action(self, name):
        def handler(s, e):
            self.run(name)
        return handler

    def on_run(self, s, e):
        self.run(None)

    def run(self, pressed):
        try:
            inputs = []
            for d in self.spec["inputs"]:
                if d["kind"] == "button":
                    v = (d["name"] == pressed)
                else:
                    row = [r for r in self.rows
                           if r.name == d["name"]][0]
                    v = row.value()
                inputs.append((d["name"], v))
        except ValueError as ex:
            self.show_text("Error: {}".format(ex))
            return
        self.show_text("running ...")
        try:
            Rhino.RhinoApp.Wait()
        except Exception:
            pass
        RUNNER.run(self.tool_id, inputs)

    def show_text(self, text):
        RUNNER.settings[self.tool_id]["info"] = text
        if self.info is not None:
            self.info.Text = text

    def show(self, res):
        self.show_text(res.info_text())

    def refresh(self):
        for r in self.rows:
            r.fill_choices()


# ================================================= the panel

class PanelView(object):
    def __init__(self):
        self.tools = {}
        parts = [label("MURMELI " + data.VERSION, "", True)]
        for section, ids in data.SECTIONS:
            exp = ef.Expander()
            exp.Header = label(section, "", True)
            items = []
            for tid in ids:
                tv = ToolView(tid, self)
                self.tools[tid] = tv
                items.append(tv.control)
            if not items:
                items.append(label("no tools here yet"))
            exp.Content = vstack(items, 2, 4)
            exp.Expanded = bool(ids)
            parts.append(exp)
        root = vstack(parts, 8, 8)
        sc = ef.Scrollable()
        try:
            # 'None' is a Python keyword: by name, through .NET
            sc.Border = System.Enum.Parse(
                clr.GetClrType(ef.BorderType), "None")
        except Exception:
            pass
        sc.ExpandContentWidth = True
        sc.ExpandContentHeight = False
        sc.Content = root
        self.control = sc
        RUNNER.listeners.append(self.on_result)

    def on_result(self, tool_id, res):
        tv = self.tools.get(tool_id)
        if tv is not None:
            tv.show(res)
        for t in self.tools.values():
            t.refresh()

    def close(self):
        try:
            RUNNER.listeners.remove(self.on_result)
        except ValueError:
            pass
