#! python3
"""Puts the MURMELI forms into the docked panels of the
MURMELIPanel plug-in (run by the plug-in, not by hand)."""
import sys

if sys.version_info[0] >= 3:
    import System
    dom = System.AppDomain.CurrentDomain
    dom.SetData("murmeli_ran", "1")
    lib = str(dom.GetData("murmeli_pylib"))
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import murmeli_panel
    murmeli_panel.attach(dom.GetData("murmeli_panels"))
