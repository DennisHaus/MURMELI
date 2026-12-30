"""Runs MURMELI component scripts outside Grasshopper.

The scripts are the ones of the Grasshopper components, unchanged.
They read their inputs as globals and through ghenv.Component, and
leave their outputs as globals named in OUTPUT_NAMES. This module
plays the part of Grasshopper: it sets the globals, offers a
stand-in component (messages, Message line, InstanceGuid, input and
output parameters, ExpireSolution) and collects the outputs.

Background jobs (swisstopo map, Orthophoto download) call
ExpireSolution from the UI thread when they have news. The tool is
then run again with the inputs of its last run, buttons released,
as Grasshopper would.
"""

import base64
import importlib.util
import sys
import time
import traceback
import uuid
import zlib

import System
import Rhino
import Rhino.Geometry as rg

from . import tools_data as data

GH_PLUGIN = System.Guid("b45a29b1-4343-4035-989e-044e8580d9cf")
GUID_NS = uuid.UUID("c7dd8f74-d720-425f-b8f1-85a420c21f36")
ROOT_LAYER = "MURMELI"

# module name to import -> package name for pip
PACKAGE_MODULES = {"pillow": "PIL",
                   "imageio-ffmpeg": "imageio_ffmpeg"}


# ============================================ Grasshopper stand-in

class Goo(object):
    """Wraps a value as Grasshopper goo (raw_items reads .Value)."""

    def __init__(self, value):
        self.Value = value

    def ScriptVariable(self):
        return self.Value


class VolatileData(object):
    def __init__(self, values):
        self._values = list(values)

    def AllData(self, skip_nulls=True):
        return [Goo(v) for v in self._values
                if not (skip_nulls and v is None)]

    @property
    def DataCount(self):
        return len(self._values)

    @property
    def IsEmpty(self):
        return not self._values


class Param(object):
    def __init__(self, name, description="", values=None):
        self.Name = name
        self.NickName = name
        self.Description = description
        self.Hidden = False
        self.Optional = True
        self.VolatileData = VolatileData(values or [])
        self.SourceCount = 1 if values else 0


class Params(object):
    def __init__(self):
        self.Input = []
        self.Output = []


class Component(object):
    """What the scripts see as ghenv.Component."""

    def __init__(self, tool_id, runner):
        spec = data.TOOLS[tool_id]
        self.tool_id = tool_id
        self.runner = runner
        self.Name = spec["name"]
        self.NickName = spec["nick"]
        self.Description = spec["summary"]
        self.Message = ""
        self.InstanceGuid = System.Guid(
            str(uuid.uuid5(GUID_NS, spec["key"])))
        self.Params = Params()
        self.messages = []
        self.Locked = False
        self.Hidden = False

    def reset(self, inputs):
        self.messages = []
        self.Message = ""
        self.Params = Params()
        spec = data.TOOLS[self.tool_id]
        tips = {d["name"]: d["tip"] for d in spec["inputs"]}
        for name, values in inputs:
            self.Params.Input.append(
                Param(name, tips.get(name, ""), values))
        for d in spec["outputs"]:
            self.Params.Output.append(Param(d["name"], d["tip"]))

    def AddRuntimeMessage(self, level, text):
        self.messages.append((str(level), str(text)))

    def ClearRuntimeMessages(self):
        self.messages = []

    def ExpireSolution(self, recompute=True):
        self.runner.expired(self.tool_id)

    def ExpirePreview(self, redraw=True):
        pass

    def OnDisplayExpired(self, redraw=True):
        pass

    def OnPingDocument(self):
        return None


class GhEnv(object):
    def __init__(self, component):
        self.Component = component


# ===================================================== results

class Result(object):
    def __init__(self, tool_id):
        self.tool_id = tool_id
        self.outputs = {}
        self.messages = []
        self.message = ""
        self.seconds = 0.0
        self.crash = None
        self.baked = 0

    def info_text(self):
        lines = []
        if self.crash:
            lines.append("Error: " + self.crash)
        for level, text in self.messages:
            tag = {"Error": "Error: ", "Warning": "Warning: "}.get(
                level, "")
            lines.append(tag + text)
        info = self.outputs.get("info")
        if isinstance(info, (list, tuple)):
            info = "\n".join(str(x) for x in flatten(info))
        if info:
            lines.append(str(info))
        legend = self.outputs.get("legend")
        if isinstance(legend, str) and legend:
            lines.append(legend)
        tail = "{:.1f} s".format(self.seconds)
        if self.message:
            tail = self.message + ", " + tail
        if self.baked:
            tail += ", {} object(s) added".format(self.baked)
        lines.append(tail)
        return "\n".join(lines)


def flatten(v):
    if isinstance(v, (list, tuple)):
        out = []
        for x in v:
            out += flatten(x)
        return out
    return [] if v is None else [v]


def unwrap(v):
    """Grasshopper-safe output -> plain value (clouds were wrapped
    as GH_PointCloud by gh_safe)."""
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return [unwrap(x) for x in v]
    if type(v).__name__.startswith("GH_"):
        try:
            return v.Value
        except Exception:
            return v
    return v


def kind_of(v):
    """Rough kind of an output value, for 'last result' choices."""
    items = flatten(v)
    if not items:
        return None
    x = items[0]
    if isinstance(x, str):
        return "text"
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return "number"
    if isinstance(x, (rg.Point3d, rg.Point)):
        return "point"
    if isinstance(x, (rg.Curve, rg.Line, rg.Polyline)):
        return "curve"
    if isinstance(x, rg.PointCloud):
        return "cloud"
    if isinstance(x, rg.Mesh):
        return "mesh"
    if isinstance(x, rg.GeometryBase):
        return "geometry"
    return None


def doc_geometry(v):
    """Value -> geometry that can be added to the document."""
    if isinstance(v, rg.Point3d):
        return rg.Point(v)
    if isinstance(v, rg.Line):
        return rg.LineCurve(v)
    if isinstance(v, rg.Polyline):
        return rg.PolylineCurve(v)
    if isinstance(v, rg.GeometryBase):
        return v
    return None


def signature(outs):
    """Cheap fingerprint of the geometry outputs: a background
    re-run with the same geometry adds nothing new."""
    parts = []
    for name in sorted(outs):
        geo = [doc_geometry(x) for x in flatten(outs[name])]
        geo = [g for g in geo if g is not None]
        if not geo:
            continue
        bb = rg.BoundingBox.Empty
        for g in geo:
            try:
                bb.Union(g.GetBoundingBox(False))
            except Exception:
                pass
        parts.append("{}:{}:{:.3f}:{:.3f}:{:.3f}:{:.3f}".format(
            name, len(geo), bb.Min.X, bb.Min.Y, bb.Max.X, bb.Max.Y))
    return "|".join(parts)


# ====================================================== runner

class Runner(object):
    """Keeps one stand-in component per tool, the inputs of the
    last run (for background re-runs) and the last results."""

    def __init__(self):
        self.components = {}
        self.codes = {}
        self.last_inputs = {}
        self.last_ids = {}
        self.last_sig = {}
        self.results = {}      # "tool/output" -> dict
        self.listeners = []    # callables(tool_id, result)
        self.busy = False
        self.pending = set()
        self.settings = {}     # tool_id -> {"bake": {...}, ...}
        self.packages_ok = set()

    # ------------------------------------------------- set-up

    def component(self, tool_id):
        c = self.components.get(tool_id)
        if c is None:
            c = Component(tool_id, self)
            self.components[tool_id] = c
        return c

    def code(self, tool_id):
        c = self.codes.get(tool_id)
        if c is None:
            spec = data.TOOLS[tool_id]
            src = zlib.decompress(base64.b64decode(
                "".join(data.CODE[tool_id]))).decode("utf-8")
            c = compile(src, "MURMELI_{}.py".format(spec["key"]),
                        "exec")
            self.codes[tool_id] = c
        return c

    def ensure_grasshopper(self):
        try:
            Rhino.PlugIns.PlugIn.LoadPlugIn(GH_PLUGIN)
        except Exception:
            pass

    def ensure_packages(self, tool_id):
        need = list(data.TOOLS[tool_id]["requires"])
        missing = [p for p in need if p not in self.packages_ok
                   and importlib.util.find_spec(
                       PACKAGE_MODULES.get(p, p)) is None]
        if missing and data.BOOT:
            say("MURMELI: installing Python packages ({}) ..."
                .format(", ".join(missing)))
            src = zlib.decompress(base64.b64decode(
                "".join(data.BOOT))).decode("utf-8")
            exec(compile(src, "murmeli_boot.py", "exec"),
                 {"__name__": "murmeli_boot"})
            importlib.invalidate_caches()
            missing = [p for p in missing
                       if importlib.util.find_spec(
                           PACKAGE_MODULES.get(p, p)) is None]
        if missing:
            raise RuntimeError(
                "Python package(s) missing: {}. Run the Grasshopper "
                "component once, it installs them.".format(
                    ", ".join(missing)))
        self.packages_ok.update(need)

    # --------------------------------------------------- run

    def run(self, tool_id, inputs, auto=False):
        """inputs: list of (name, value). List inputs get a list,
        item inputs a value or None, as from Grasshopper."""
        if self.busy:
            self.pending.add(tool_id)
            return None
        self.busy = True
        spec = data.TOOLS[tool_id]
        res = Result(tool_id)
        t0 = time.time()
        meter = False
        try:
            self.ensure_grasshopper()
            self.ensure_packages(tool_id)
            comp = self.component(tool_id)
            listed = {d["name"]: d["list"] for d in spec["inputs"]}
            comp.reset([(n, v if listed.get(n) else
                         ([] if v is None else [v]))
                        for n, v in inputs])
            g = {"__name__": "murmeli_" + spec["key"],
                 "ghenv": GhEnv(comp)}
            for name, value in inputs:
                g[name] = value
            if not spec["has_meter"] and not auto:
                meter = status_meter(spec["name"])
            exec(self.code(tool_id), g)
            names = g.get("OUTPUT_NAMES") or [
                d["name"] for d in spec["outputs"]]
            res.outputs = {n: unwrap(g.get(n)) for n in names}
            res.messages = list(comp.messages)
            res.message = comp.Message or ""
        except Exception as e:
            res.crash = "{}: {}".format(type(e).__name__, e)
            say("MURMELI {}: {}".format(spec["name"],
                                        traceback.format_exc()))
        finally:
            if meter:
                status_meter_off()
            self.busy = False
        res.seconds = time.time() - t0
        if not auto:
            self.last_inputs[tool_id] = [
                (n, self.released(tool_id, n, v)) for n, v in inputs]
        if res.outputs:
            self.remember(tool_id, res)
            try:
                res.baked = self.bake(tool_id, res, auto)
            except Exception as e:
                res.messages.append(
                    ("Warning", "Results not added: {}".format(e)))
        say("MURMELI {}: {}".format(
            spec["name"], res.info_text().split("\n")[-1]))
        for f in list(self.listeners):
            try:
                f(tool_id, res)
            except Exception:
                pass
        self.run_pending()
        return res

    def released(self, tool_id, name, value):
        """Button inputs are False in background re-runs."""
        for d in data.TOOLS[tool_id]["inputs"]:
            if d["name"] == name and d["kind"] == "button":
                return False
        return value

    def expired(self, tool_id):
        """ExpireSolution from a script or its background job."""
        if tool_id not in self.last_inputs:
            return
        if self.busy:
            self.pending.add(tool_id)
            return
        self.run(tool_id, self.last_inputs[tool_id], auto=True)

    def run_pending(self):
        while self.pending and not self.busy:
            tid = self.pending.pop()
            if tid in self.last_inputs:
                self.run(tid, self.last_inputs[tid], auto=True)

    # ------------------------------------------- last results

    def remember(self, tool_id, res):
        spec = data.TOOLS[tool_id]
        for name, v in res.outputs.items():
            if name == "info" or v is None:
                continue
            k = kind_of(v)
            if k is None:
                continue
            key = "{}/{}".format(tool_id, name)
            self.results[key] = {
                "label": "{}: {}".format(spec["name"], name),
                "kind": k, "value": v, "time": time.time()}

    def choices(self, accepts):
        """Last results whose kind an input accepts, newest first."""
        out = [(k, r) for k, r in self.results.items()
               if r["kind"] in accepts]
        out.sort(key=lambda kr: -kr[1]["time"])
        return out

    # ---------------------------------------------- baking

    def bake_names(self, tool_id):
        spec = data.TOOLS[tool_id]
        st = self.settings.setdefault(tool_id, {})
        on = st.setdefault("bake", {d["name"]: d["bake"]
                                    for d in spec["outputs"]})
        return [n for n, v in on.items() if v]

    def bake(self, tool_id, res, auto):
        """Adds the geometry outputs to the document, one layer per
        output: MURMELI::<tool>::<output>."""
        doc = Rhino.RhinoDoc.ActiveDoc
        if doc is None:
            return 0
        spec = data.TOOLS[tool_id]
        names = self.bake_names(tool_id)
        outs = {n: res.outputs.get(n) for n in names
                if res.outputs.get(n) is not None}
        geo = {n: [g for g in (doc_geometry(x)
                                for x in flatten(v)) if g]
               for n, v in outs.items()}
        geo = {n: g for n, g in geo.items() if g}
        if not geo:
            return 0
        # numbers too: a form inside the same outline is new
        sig = signature(outs) + "|" + repr(sorted(
            (n, v) for n, v in res.outputs.items()
            if isinstance(v, (int, float))))
        if auto and sig == self.last_sig.get(tool_id):
            return 0
        self.last_sig[tool_id] = sig
        st = self.settings.setdefault(tool_id, {})
        rec = doc.BeginUndoRecord("MURMELI " + spec["name"])
        try:
            if st.get("replace", True):
                for oid in self.last_ids.get(tool_id, []):
                    try:
                        doc.Objects.Delete(oid, True)
                    except Exception:
                        pass
            ids = []
            for name, items in geo.items():
                idx = layer_index(doc, [ROOT_LAYER, spec["name"],
                                        name])
                for g in items:
                    att = Rhino.DocObjects.ObjectAttributes()
                    att.LayerIndex = idx
                    att.Name = "{} {}".format(spec["name"], name)
                    oid = doc.Objects.Add(g, att)
                    if oid != System.Guid.Empty:
                        ids.append(oid)
            self.last_ids[tool_id] = ids
        finally:
            doc.EndUndoRecord(rec)
        doc.Views.Redraw()
        return len(ids)


def layer_index(doc, parts):
    """Index of the layer A::B::C, created when missing."""
    parent = System.Guid.Empty
    idx = -1
    path = []
    for p in parts:
        path.append(p)
        full = "::".join(path)
        idx = doc.Layers.FindByFullPath(full, -1)
        if idx < 0:
            lay = Rhino.DocObjects.Layer()
            lay.Name = p
            if parent != System.Guid.Empty:
                lay.ParentLayerId = parent
            idx = doc.Layers.Add(lay)
        parent = doc.Layers[idx].Id
    return idx


# ================================================= status bar

def status_meter(label):
    try:
        import Rhino.UI
        Rhino.UI.StatusBar.ShowProgressMeter(
            0, 100, "MURMELI " + label, True, True)
        Rhino.UI.StatusBar.UpdateProgressMeter(10, True)
        Rhino.RhinoApp.Wait()
        return True
    except Exception:
        return False


def status_meter_off():
    try:
        import Rhino.UI
        Rhino.UI.StatusBar.HideProgressMeter()
    except Exception:
        pass


def say(text):
    try:
        Rhino.RhinoApp.WriteLine(text)
    except Exception:
        print(text)


RUNNER = Runner()
