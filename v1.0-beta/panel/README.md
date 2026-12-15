# MURMELI panel (Rhino 8)

A side panel in Rhino that runs the MURMELI tools without opening
Grasshopper. The forms are built from the component headers; the
component scripts run unchanged.

This first build has 10 tools:

- 1 Import: 01 swisstopo Download, 59 Site Plan, 71 Orthophoto,
  03 Import LAS LAZ COPC, 04 Import XYZ
- 3a Spatial Analysis: 24 Contours, 25 Hachures, 26 Section,
  28 Slope Analysis, 39 Flood

The other sections are there but empty for now.

## Using it

Command `Murmeli` opens the panel in the side bar. `MurmeliWindow`
opens the same panel as a floating window.

Every tool has a form:

- number and text fields with the component defaults, switches for
  True/False, drop-down lists where the header numbers the choices
  (e.g. `product`, `mode`, `storm`)
- `Pick` for curves, points and terrain in the model; points can
  also be typed as `x, y, z` (several separated by `;`)
- `from result ...` takes an output of an earlier run as input,
  e.g. `swisstopo Download: files` for `path` of the LAS import,
  `swisstopo Download: shift` for `origin`, `Import LAS: cloud`
  for `terrain` of Section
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

The panel is a Python class derived from `Eto.Forms.Panel`,
registered with `Rhino.UI.Panels.RegisterPanel` the first time
`Murmeli` runs. Script plug-ins have no supported way to do this.
If Rhino refuses, `Murmeli` writes the reason to the command line
and opens the floating window instead.

## Building

Run with each release, after `assemble.py` and `build_uo.py`:

```
cd v1.0-beta/source/panel
python3 build_panel.py --build
```

Without `--build` only the project is written. The script takes
the component code from `v1.0-beta/scripts/` if `assemble.py`
wrote it there, otherwise from the scripts inside
`v1.0-beta/UserObjects/*.ghuser`. It writes:

```
panel/lib/murmeli_panel/   panel code and tools_data.py (forms,
                           descriptions, compressed scripts, icons)
panel/commands/            Murmeli.py, MurmeliWindow.py
panel/MURMELI_Panel.rhproj Rhino 8 Script Editor project
```

`--build` calls Rhino's `rhinocode project build` (found in
`/Applications/Rhino 8.app/Contents/Resources/bin/` or
`C:\Program Files\Rhino 8\System\`; Rhino may be closed). The
plug-in lands in `panel/build/rh8/`, the package is copied to
`v1.0-beta/MURMELI_1.0_beta_Panel.yak`.

Options: `--tools 01,03,26` or `--tools all`, `--version 1.0.1`,
`--rhinocode PATH`.

The build prints one line per tool and a `check:` line for every
input or output without a description and every input name that
equals a Python built-in or a function of the script.

`python3 smoke_panel.py` runs every tool once through the adapter
with mocks instead of Rhino (empty inputs, then a background
re-run).

Edit the files in `source/panel/`; everything in `panel/` except
this README is generated.

## Installing

Package Manager: `_PackageManager`, gear icon, add the folder with
the `.yak` as a source, search `MURMELIPanel`, install, restart.
Or drag `panel/build/rh8/MURMELIPanel.rhp` onto Rhino for a test.

The tools need numpy and scipy (Import LAS also laspy and lazrs,
Orthophoto pillow). If one is missing, the panel runs the MURMELI
package set-up once (`~/.rhinocode/murmeli-site`).
