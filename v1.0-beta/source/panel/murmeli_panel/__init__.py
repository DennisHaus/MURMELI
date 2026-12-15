"""MURMELI panel for Rhino 8: the MURMELI tools without
Grasshopper.

    import murmeli_panel
    murmeli_panel.show(False)     # floating window
    murmeli_panel.attach(panels)  # fill the plug-in's panels

The MURMELIPanel plug-in (source/panel/plugin) registers the
docked panel and calls attach(). show(True) is for the Script
Editor project: it registers a Python class derived from
Eto.Forms.Panel and opens a window if Rhino refuses it.
"""

import base64

import System
import Rhino
import Eto.Drawing as ed
import Eto.Forms as ef

from . import tools_data as data
from .runner import RUNNER, say
from .view import PanelView

PLUGIN_ID = "27d69393-2af2-4a19-820f-cc35ca027ffd"
CAPTION = "MURMELI"

_STATE = {"type": None, "registered": False, "window": None,
          "error": None}


# ============================================== docked panel

def _host_type():
    """.NET type Rhino instantiates for the panel (defined once
    per Rhino session)."""
    if _STATE["type"] is not None:
        return _STATE["type"]
    import clr
    dom = System.AppDomain.CurrentDomain
    old = dom.GetData("murmeli_panel_type")
    if old is not None:
        # module imported again in this session: the type exists
        _STATE["type"] = old
        _STATE["registered"] = True
        return old

    class MurmeliPanelHost(ef.Panel):
        __namespace__ = "Murmeli.Panel"

        def __init__(self, *args):
            super().__init__()
            self.Content = _new_view(self)

    _STATE["cls"] = MurmeliPanelHost
    _STATE["type"] = clr.GetClrType(MurmeliPanelHost)
    dom.SetData("murmeli_panel_type", _STATE["type"])
    return _STATE["type"]


def _new_view(owner):
    view = PanelView()
    try:
        owner.UnLoad += lambda s, e: view.close()
    except Exception:
        pass
    return view.control


def _plugin():
    p = Rhino.PlugIns.PlugIn.Find(System.Guid(PLUGIN_ID))
    if p is not None:
        return p
    for pid in Rhino.PlugIns.PlugIn.GetInstalledPlugIns().Keys:
        try:
            q = Rhino.PlugIns.PlugIn.Find(pid)
        except Exception:
            q = None
        if q is not None and "MURMELI" in str(q.Name).upper():
            return q
    return None


def _icon():
    """System.Drawing.Icon from the .ico in tools_data."""
    try:
        raw = bytearray(base64.b64decode(
            "".join(data.PANEL_ICO)))
        arr = System.Array[System.Byte](raw)
        import System.Drawing as sd
        return sd.Icon(System.IO.MemoryStream(arr))
    except Exception:
        try:
            import System.Drawing as sd
            return sd.SystemIcons.Application
        except Exception:
            return None


def _open_docked():
    plugin = _plugin()
    if plugin is None:
        raise RuntimeError("the MURMELI plug-in is not loaded "
                           "(run from the installed .rhp)")
    t = _host_type()
    pid = t.GUID
    if not _STATE["registered"]:
        Rhino.UI.Panels.RegisterPanel(plugin, t, CAPTION, _icon())
        _STATE["registered"] = True
    Rhino.UI.Panels.OpenPanel(pid)
    doc = Rhino.RhinoDoc.ActiveDoc
    inst = None
    try:
        inst = Rhino.UI.Panels.GetPanel(pid, doc)
    except Exception:
        inst = None
    if inst is not None:
        try:
            if inst.Content is None:
                inst.Content = _new_view(inst)
        except Exception:
            pass
    try:
        return bool(Rhino.UI.Panels.IsPanelVisible(pid))
    except Exception:
        return inst is not None


# ============================================ floating window

def _open_window():
    w = _STATE.get("window")
    if w is not None:
        try:
            w.BringToFront()
            w.Focus()
            return
        except Exception:
            _STATE["window"] = None
    form = ef.Form()
    form.Title = CAPTION
    form.Resizable = True
    form.Minimizable = False
    form.Maximizable = False
    form.ClientSize = ed.Size(380, 760)
    view = PanelView()
    form.Content = view.control
    try:
        form.Owner = Rhino.UI.RhinoEtoApp.MainWindow
    except Exception:
        pass

    def closed(s, e):
        view.close()
        _STATE["window"] = None
    form.Closed += closed
    _STATE["window"] = form
    form.Show()


# ===================================================== entry

def show(dock=True):
    """Opens the panel; returns 'docked' or 'window'."""
    if dock:
        try:
            if _open_docked():
                return "docked"
            _STATE["error"] = "Rhino did not show the panel"
        except Exception as e:
            _STATE["error"] = "{}: {}".format(type(e).__name__, e)
        say("MURMELI: no docked panel ({}); opening a window "
            "instead. Please send this line to the developer."
            .format(_STATE["error"]))
    _open_window()
    return "window"


def attach(panels):
    """Fills the panels the MURMELIPanel plug-in made (Eto
    panels with a 'loading' label) with the MURMELI forms."""
    n = 0
    for p in list(panels or []):
        try:
            if str(p.Tag) == "murmeli":
                continue
            p.Content = _new_view(p)
            p.Tag = "murmeli"
            n += 1
        except Exception as e:
            say("MURMELI: panel not filled: {}".format(e))
            _show_error(p, e)
    return n


def _show_error(panel, e):
    """The error in the panel itself, so it does not stay on
    'loading'."""
    try:
        import traceback
        box = ef.TextArea()
        box.ReadOnly = True
        box.Wrap = True
        box.Text = ("MURMELI could not build the panel:\n\n"
                    + traceback.format_exc())
        panel.Content = box
    except Exception:
        pass


def tools():
    """Tool numbers and names in this build."""
    return [(k, v["name"]) for k, v in sorted(data.TOOLS.items())]


__all__ = ["show", "attach", "tools", "RUNNER"]
