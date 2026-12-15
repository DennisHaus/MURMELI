#! python3
"""Opens the MURMELI tools in a floating window (command
MurmeliWindow of the MURMELIPanel plug-in)."""
import sys

if sys.version_info[0] >= 3:
    import System
    dom = System.AppDomain.CurrentDomain
    dom.SetData("murmeli_ran", "1")
    lib = str(dom.GetData("murmeli_pylib"))
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import murmeli_panel
    murmeli_panel.show(False)
