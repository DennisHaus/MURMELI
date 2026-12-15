# MURMELI panel (Rhino 8)

A side panel in Rhino that runs the MURMELI tools without opening
Grasshopper. The forms are built from the component headers; the
component scripts run unchanged.

It has all components except the installer (00) and the Astra 2
camera (06, 67): 77 tools in the sections 1 Import to 5 Export.
Traces, Bands, Space-Time Stack and Displacement (3b) and Erosion
(4b) are placed by the table TEMPORAL in build_panel.py, as their
headers still say '3 Analysis' and '4 Design'. A header that names
3b or 4b is followed directly.

## Using it

Command `Murmeli` opens the panel in the side bar. `MurmeliWindow`
opens the same panel as a floating window.

Every tool has a form:

- number and text fields with the component defaults, switches for
  True/False, drop-down lists where the header numbers the choices
  (e.g. `product`, `mode`, `storm`)
- `Pick` for curves, points and terrain in the model; points can
  also be typed as `x, y, z` (several separated by `;`)
- `or use an output of an earlier run ...` appears under an input
  once a tool has produced something that fits it, and passes
  that output on directly, like a wire in Grasshopper: e.g.
  `swisstopo Download: files` for `path` of the LAS import,
  `swisstopo Download: shift` for `origin`,
  `Import LAS LAZ COPC: cloud` for `terrain` of Section. Before
  the first run there is nothing to choose and the list is
  hidden.
- text inputs that take several values (colours, labels,
  catchment numbers) are separated with `;`
- `Run`, and one button per Grasshopper button input (`browse`,
  `download`, `bake`)
- `add`: outputs added to the model, each on its own layer
  `MURMELI::<tool>::<output>`, e.g. `MURMELI::Flood::water`. With
  `replace the previous result` on, the objects of the last run
  are removed first. One Undo removes a whole run.
- the text box shows `info`, warnings and errors of the run

Hover a field name for the description of the input.

## How it works

`lib/murmeli_panel/runner.py` stands in for Grasshopper. It sets
the inputs as globals (lists for list inputs, a value or `None`
otherwise), gives the script a `ghenv.Component` with messages,
`Message`, `InstanceGuid`, input and output parameters and
`ExpireSolution`, runs the script and reads the globals named in
`OUTPUT_NAMES`. Point clouds wrapped as `GH_PointCloud` are
unwrapped.

Background jobs call `ExpireSolution` when they have news (the
swisstopo map in the browser, the Orthophoto download). The tool
then runs again with the inputs of its last run and the buttons
released. A background run adds geometry only when it differs
from the last one, so the 1.5 s progress ticks of the Orthophoto
download do not refill the model.

Each tool keeps one fixed `InstanceGuid`, so `scriptcontext.sticky`
(map area, simulations, download jobs) stays valid between runs.

The docked panel comes from a small C# plug-in,
`MURMELIPanel.rhp` (`source/panel/plugin/MurmeliPanel.cs`). It
registers the panel and the commands, and when the panel opens it
runs `python/attach.py` with `_-RunPythonScript`, which fills the
panel with the forms from `murmeli_panel`. If the panel cannot be
registered, `Murmeli` opens the floating window and writes the
reason to the command line.

## Building

Run with each release, after `assemble.py` and `build_uo.py`
(no Rhino needed):

```
cd v1.0-beta/source/panel
python3 build_panel.py --package
```

The script takes the component code from `v1.0-beta/scripts/` if
`assemble.py` wrote it there, otherwise from the scripts inside
`v1.0-beta/UserObjects/*.ghuser`, and writes:

```
panel/lib/murmeli_panel/   panel code and tools_data.py (forms,
                           descriptions, compressed scripts, icons)
v1.0-beta/MURMELI_1.0_beta_Panel.yak   Rhino package
v1.0-beta/MURMELI_1.0_beta_Panel.zip   the same as a zip
```

Options: `--tools 24,26` builds only some tools (default: all).

The build prints one line per tool and a `check:` line for every
input or output without a description and every input name that
equals a Python built-in or a function of the script.

`plugin/bin/MURMELIPanel.rhp` is committed. Rebuild it only when
`plugin/MurmeliPanel.cs` changes: `python3 plugin/build_plugin.py`
(needs the .NET SDK 8 and the Python packages `cryptography` and
`dnfile`; no Rhino, no RhinoCommon package).

`python3 smoke_panel.py` runs every tool once through the adapter
with mocks instead of Rhino (empty inputs, then a background
re-run).

`panel/MURMELI_Panel.rhproj` and `panel/commands/` are a second
route: a Script Editor project, built with
`python3 build_panel.py --build` on a machine with Rhino 8. That
plug-in tries to register the panel from Python and falls back to
the window. Install only one of the two plug-ins, both have the
command `Murmeli`.

Edit the files in `source/panel/`; everything in `panel/` except
this README is generated.

## Installing

Drag `MURMELI_1.0_beta_Panel.yak` onto the Rhino window and
restart Rhino. If Rhino does not take the `.yak`: unpack
`MURMELI_1.0_beta_Panel.zip` into a folder that stays, drag
`MURMELIPanel.rhp` from it onto Rhino and restart. The `python`
folder must stay next to the `.rhp`. On Windows, a downloaded
`.rhp` may be blocked: right-click the file, Properties, tick
Unblock.

Remove it in Rhino under Options/Settings > Plug-ins, or in the
Package Manager.

The tools need numpy and scipy (Import LAS also laspy and lazrs,
Orthophoto pillow). If one is missing, the panel runs the MURMELI
package set-up once (`~/.rhinocode/murmeli-site`).
