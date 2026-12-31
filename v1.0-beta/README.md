# MURMELI 1.0 beta

Rhino 8 Grasshopper plug-in for terrain work in landscape
architecture: Swiss geodata import, tools, analysis, terrain
design and 3D printing. All components are Python 3 scripts for
the Rhino 8 Script Editor, delivered as Grasshopper user objects
that install by copying.

## Installing

With the installer (Rhino 8)
1. Drag `MURMELI_1.0_beta_Installer.ghuser` onto the Grasshopper
   canvas.
2. Connect a Boolean Toggle to `install` and set it to True.
   With `remove_old` set to True, the files of MURMELI 0.8 / 0.9
   (tab "Murmeli") are moved into the folder
   `MURMELI_0.x_backup` next to the User Object folder. Nothing
   is deleted.
3. Restart Rhino. The components appear in the tab MURMELI,
   subtabs 0 Installer to 5 Export. The installer puts a copy of
   itself into 0 Installer, for later updates.

The installer writes the components into the subfolder
`MURMELI` of the User Object folder (Windows and macOS). Files
that are already up to date are left alone; `overwrite` = False
keeps files you changed yourself. Components that were renamed
since an earlier 1.0 (e.g. Form Point, now Relative Point) are
moved to `MURMELI_0.x_backup/MURMELI_previous`. Running the
installer also installs MURMELI's Python packages (see below).
An installer older than the installed MURMELI changes nothing (each
installer carries a build stamp), so the copy in the tab 0
Installer cannot undo a newer installation.

Without Grasshopper, as a Rhino panel (Rhino 8)
1. Drag `MURMELI_1.0_beta_Panel.yak` onto the Rhino window and
   restart Rhino.
2. Type `Murmeli`. A docked panel opens with 80 tools: a form
   per tool, Pick buttons, Run; results on layers
   `MURMELI::<tool>::<output>`. `MurmeliWindow` opens it as a
   window. The Astra 2 components are in Grasshopper only.
The panel carries its own copy of the components, so it works
without the installer, and the installer without it. See
`panel/README.md`.

By hand: copy all files from `UserObjects/` (or
`UserObjects_white/` for white icons in dark mode) into the Grasshopper
User Object folder (File > Special Folders > User Object Folder)
and restart Rhino.

MURMELI installs its Python packages itself, once, with one pip
call into its own folder `~/.rhinocode/murmeli-site` (numpy 2.0.2,
scipy, laspy, lazrs, pillow, imageio-ffmpeg; the Astra 2 driver
pyorbbecsdk2 when first needed). The first component (or the
installer) takes about a minute for this; Rhino's command line
shows the progress. The components do not use Rhino's `# r:`
package lines: Rhino installs those per component, each with its
dependencies, into a shared environment, and on Windows a later
install that replaces a loaded numpy fails and leaves the
environment "corrupted". Components that were placed on a canvas
before an update keep their old code: replace them with fresh ones
from the tab.

If Rhino still reports `Environment "default" is corrupted`,
`Starting a new context is not allowed` or `... is already
loaded`: these come from components of an earlier MURMELI build
that still use `# r:` lines. Replace them on the canvas, restart
Rhino, and if the message stays run Tools > Advanced > Reset Python
3 (CPython) Runtime in the Script Editor and restart again. To
reinstall MURMELI's packages, delete `~/.rhinocode/murmeli-site`.

## Contents

```
MURMELI_1.0_beta_Installer.ghuser    installs everything in one step
MURMELI_1.0_beta_Panel.yak           the tools as a Rhino panel,
                                     without Grasshopper
MURMELI_1.0_beta_Panel.zip           the same, to unpack by hand
MURMELI_1.0_beta_Documentation.pdf   all components, A4, 15 pages
MURMELI_1.0_overview.png             all icons by tab
icons/              one icon per component (svg, png 24 and 48,
                    black and white)
UserObjects/        78 .ghuser files, black icons
UserObjects_white/  the same with white icons (dark mode)
source/             the code everything is built from: lib/
                    (shared modules), comp/ (one file per
                    component), assemble.py, userobjects/
                    (builds the .ghuser files), panel/
                    (builds the Rhino panel)
panel/              Rhino 8 panel: the tools without
                    Grasshopper (command Murmeli), see
                    panel/README.md
```

## Components

| Tab | Key | Component |
|---|---|---|
| 0 Installer | 00 | MURMELI Installer |
| 1 Import: swisstopo | 01 | swisstopo Download, area drawn in the model or on the swisstopo map |
|  | 59 | Site Plan: layers for a Situationsplan from the swisstopo base map or OpenStreetMap, with bake |
|  | 71 | Orthophoto: SWISSIMAGE or the swisstopo map as image files and over the terrain; with `years` historical maps from 1844 and aerial photos from 1926 |
|  | 79 | River Network: the rivers of swisstopo in flow direction, with names, stream order and mean flow |
| 1 Import: files | 03 | LAS / LAZ / COPC (swissSURFACE3D, also the new .copc.laz) |
|  | 04 | XYZ (swissALTI3D) |
|  | 05 | DXF (swissBUILDINGS3D) |
| 1 Import: scan | 06 | Astra 2 Scan: live point cloud at real size, snapshots, recording at an interval (film, Space-Time Stack) |
|  | 67 | Astra 2 Rig: two or more cameras over one model, taking turns, merged into one cloud |
|  | 82 | Handheld Scan: walk round a model with one camera, by stops or continuously, one cloud from all sides |
| 2 Tools: colour, points | 02 | swisstopo SWISSIMAGE: colours clouds and meshes with the orthophoto |
|  | 08 | Point Combiner |
|  | 09 | Point Thinner |
|  | 10 | Ground Filter: ground, objects, noise, and water with outlines of lakes and rivers |
|  | 11 | Point Cloud Clipper |
|  | 12 | Point z Range: highest and lowest point inside curves |
|  | 85 | Tree Finder: single trees from a scanned cloud, position, height, crown, simple volumes |
| 2 Tools: meshes | 14 | Cloud to Mesh (grid or TIN) |
|  | 15 | Mesh to Cloud |
|  | 16 | Mesh Clipper |
|  | 17 | Mesh Flipper |
|  | 18 | Mesh to Brep |
|  | 19 | Mesh to df: terrain to Docofossor's distance field and back |
| 2 Tools: position | 07 | Scan Alignment: places a scan on the terrain or on another scan, scale given or fitted |
|  | 20 | Shift to Zero: all together, or every object down to a height |
| 2 Tools: print | 22 | Print Tiles: positives and moulds that fit the printer |
|  | 23 | Print Check: watertight, manifold, normals; quick fix or ShrinkWrap |
| 2 Tools: 2D drawing | 69 | Pattern Fill: your own pattern in areas such as the forest of Site Plan |
|  | 70 | Symbols: your own symbol in place of repeated signs such as the trees of Site Plan |
|  | 72 | Overlay: a coloured mesh such as a hillshade as a semi-transparent layer, with blend modes |
|  | 40 | Legend: connect any 'legend' output, done |
|  | 66 | Chart: bars, line or area from any list, grouped by week, month, year |
|  | 68 | Gradient: colours clouds and meshes between two or more colours, also with an analysis legend |
| 3a Spatial Analysis: lines and sections | 24 | Contours (joined, smoothed, minor and major) |
|  | 25 | Hachures: flowline strokes after Lehmann, Imhof and Samsonov |
|  | 26 | Section |
|  | 27 | Section Series, with a thin sectional cloud |
| 3a Spatial Analysis: surface | 28 | Slope Analysis (slope, aspect, hillshade, relief shading, arrows, contours) |
|  | 29 | Terrain Classes |
|  | 30 | Viewshed |
|  | 31 | Cut and Fill |
|  | 32 | Deviation |
| 3a Spatial Analysis: water | 33 | Flow Lines |
|  | 34 | Water Accumulation |
|  | 35 | Watershed |
| 3a Spatial Analysis: soil | 36 | Wetness Index: where the ground tends to be wet |
|  | 37 | Erosion Risk: soil loss in t/ha/yr (RUSLE), cover from the scan |
| 3b Temporal Analysis: wetness | 38 | Wetness Event (formerly Soil Water): a rain event step by step, saturation and runoff |
|  | 60 | Wetness over Time: real daily rain (MeteoSwiss, CSV), days saturated, compare designs |
| 3b Temporal Analysis: water | 39 | Flood: heavy rain as shallow water over time, depth and speed |
|  | 56 | Bands: many runs, how often each place is wet, envelope |
|  | 73 | Currents: streamlines of the flow worked out by Flood, also for a river with inflow and discharge |
| 3b Temporal Analysis: water | 80 | Web Simulation: seven web tools in a window, terrain there and states back at the same coordinates |
| 3b Temporal Analysis: traces | 55 | Traces: water particles leaving a point every few minutes |
| 3b Temporal Analysis: change | 57 | Space-Time Stack: states layered with time as height |
|  | 58 | Displacement: movement vectors between two scans |
| 3b Temporal Analysis: sun | 84 | Sun and Shade: hours of sun and shadows over a day or a year, with trees, houses and the mountains around |
| 3b Temporal Analysis: hazard | 86 | Run-Out: paths of a debris flow or of falling rocks, reach, speed, deposit, houses touched |
| 4a Spatial Design: relative | 41 | Relative Point (Docofossor 'form') |
|  | 42 | Relative Path (Docofossor 'form') |
|  | 43 | Relative Area (Docofossor 'form') |
| 4a Spatial Design: absolute | 44 | Absolute Point (Docofossor 'level') |
|  | 45 | Absolute Path (Docofossor 'level') |
|  | 46 | Absolute Surface (Docofossor 'level') |
| 4a Spatial Design: texture and forms | 47 | Smooth |
|  | 48 | Noise |
|  | 49 | Wave |
|  | 50 | Pattern |
|  | 51 | Stamp |
|  | 52 | Drape |
| 4a Spatial Design: route | 53 | Route with a gradient limit |
| 4a Spatial Design: by hand | 81 | Earthworks: raise, dig, level and smooth by hand in the Rhino viewport, cut and fill live |
| 4b Temporal Design: processes | 54 | Erosion: the terrain after years of rain and creep, with transport arrows |
|  | 77 | Growth: trees grow year by year, crowns, volumes, canopy cover and a film |
| 4b Temporal Design: sequence | 74 | Phases: a design as a sequence, blended for any moment, cut and fill from phase to phase |
| 4b Temporal Design: events | 76 | Flood Levels: terraces at water levels, each flooded by its own return period |
|  | 75 | Space to Be Filled: a space that events fill over time, its capacity and the event at which it is full |
| 4b Temporal Design: feedback | 78 | Adjust: test, change where it fails, test again, until the terrain meets the target |
| 5 Export | 61 | Export STL |
|  | 62 | Export Cloud (.las, .laz, .xyz, .ply, .copc.laz) |
|  | 63 | Export G-code: tiles straight to the printer |
|  | 64 | Export PDF: plan at a true scale, rendered or as lines |
|  | 65 | Export Video: films of the components as MP4, top or perspective |
|  | 83 | Painted View: atmospheric picture, bird's-eye or first person, with sun, shadows and haze, in the manner of Segantini, Kirchner, Turner, Hodler, a woodblock or the pencil; mixes them; paints in flow lines and maps |
|  | 88 | Painted Film: Painted View as a film, camera path, course of the sun, states of terrain, map or water |

Within a group Grasshopper sorts the components by name.

## Scanning with the Astra 2

`quality` 1 (default) switches the camera to its high resolution
depth mode (1600 x 1200 instead of 800 x 600) and its finest depth
unit (0.1 mm instead of 1 mm, which showed as terraces on sand
models). A snapshot averages `frames` depth images per pixel
(median, default 8), removes the stray points a depth camera puts
between a near and a far surface (`edges`), and builds one point
per depth pixel, coloured from the colour image. The depth is no
longer resampled into the colour image, which made the cloud
sparse and its edges soft. Live mode uses single frames; use
`step` 2 there. `quality` 0 is the previous behaviour. `info`
shows the depth mode, the depth unit and the colour format.

`orientation` sets where Astra 2 Scan looks: 1 straight down (-Z,
default; the scan lies like a plan, top of the image = +Y, right =
+X), 2 up, 3 +X, 4 -X, 5 +Y, 6 -Y (horizontal, top of the image =
+Z). `position` is where the camera sits.

With two or more cameras, use Astra 2 Rig (67). The cameras take
turns: while one scans, the lasers of the others are off, so the
dot patterns do not disturb each other. A good layout for two
cameras is at opposite corners (e.g. north-east and south-west),
45 to 60 degrees above the table: together they see all four
walls of a box aligned with the table. Walls facing the other two
corners (north-west, south-east) are seen at a grazing angle by
both; turn the model or add cameras for those.

Calibrate once per rig with `calibrate`: put three to six balls of
the diameter in `targets` (40 mm table tennis balls work) on the
table, at different distances from each other, some raised on
blocks. With `targets` 0 the model itself is used: both cameras
are levelled on the table and the turn between them is searched on
the model, which then must not be symmetric. The calibration is
saved next to the Grasshopper file (`<name>_astra_rig.json`) and
loaded again; recalibrate after a camera moved. The table becomes
the XY plane, Y points away from the first camera. `clouds` shows
what each camera covers, `cell` 0.5 thins the double points where
they overlap.

With one camera in the hand, use Handheld Scan (82). It follows the
camera by the shape of what it sees (SLAM) and joins the scans.

- Stops (default): go to a place, hold still for a second. The scan is
  taken by itself with a sound, `frames` depth images averaged. 10 to
  20 stops round a model, at two or three heights.
- `continuous` True: move slowly, scans are taken on the way.
- `run` False, or `finish`: all scans are fitted to each other at once,
  so the error left after a full round spreads evenly, and merged. Set
  `table` to False to drop the table.

Stay 0.6 to 1.2 m away (the Astra 2 sees nothing closer than 0.6 m)
and keep part of the last view in sight. A very even model can slide:
put a few blocks or balls round it. A low sound means the position is
lost: go back to a place already scanned, or hold still somewhere and
it is searched by shape. `views` shows which sides are still missing.
Scans are kept until Rhino closes; bake or internalise the cloud. Scan
Alignment (07) brings it onto the terrain.

So far tested in simulation only: the cloud of a 400 x 300 mm model was
within 0.5 mm for 95 % of the points, and within about 2 mm with strong
noise and lens distortion.

## Gradients

Gradient (68) colours point clouds and meshes along two or more
colours between `minimum` and `maximum`, like Grasshopper's
Gradient, but a point cloud stays one object (millions of points
in a second or two). The value of a point is its height (or x, y,
or the brightness of its colours), or a number from `values` (for
example `values` of Deviation or Slope Analysis). To give any
MURMELI analysis other colours, connect its mesh and its `legend`:
the colours are read back into the numbers of the legend's range
(within a few hundredths of the range), then painted with the new
gradient. `bands` makes steps; `new_legend` goes to Legend (40).

## Icons

The installer comes with two icon sets: black, and white for
dark mode on macOS. By default (`icons` 0) Windows always gets
black icons. On macOS the installer takes the set that matches
the menu text of Rhino at the time of installing; after
switching macOS between light and dark, run the installer once
more. `icons` 1 = always black, 2 = always white.

## Legends and colours

Every analysis has a `legend` output. Connect it (or several)
to the Legend component and it draws colour bars or fields with
values, title and notes as geometry for plans. Change `size`,
`title`, `steps` or the class `names` when needed. The colours
of Slope Analysis follow Hokusai's prints: Prussian blue,
indigo, paper, sage, ochre and vermilion.

## Import

- LAS / LAZ / COPC reads .las, .laz and the cloud-optimised
  .copc.laz of the newest swissSURFACE3D tiles. COPC files are
  read level by level: a small share loads without unpacking the
  whole tile. `pct` is 0.1 % by default (a 1 km tile has about
  20 million points, 0.1 % = 20'000). Raise it step by step.
- XYZ thins regular grids by rows and columns, so the mesh still
  works; also 0.1 % by default.
- `ortho` = True on both imports colours the points with
  SWISSIMAGE. swisstopo SWISSIMAGE does the same for any cloud or
  mesh, e.g. edited terrain or an aligned scan.
- swisstopo Download: press `map`, click two corners on the
  swisstopo map (map or aerial image) and press 'Use this area'.
  With `ortho` the SWISSIMAGE orthophoto of every tile is saved
  next to it (JPG with world file); the LAS and XYZ imports then
  colour the points with it, offline.
  The area is kept until you choose again. Connect `shift` to
  `origin` of the imports; `area_out` is the area in the model.
- Imports share an origin: connect `shift` of one import to
  `origin` of the others, and the data lines up.

## Design

All design tools work directly on point clouds and meshes. A
coarse mesh is subdivided automatically where a tool changes the
terrain (input `refine`: 0 = automatic, a length = finest edge,
-1 = off), so small forms, waves and stamps also show on a
coarse grid mesh. Every point of a cloud is moved; to keep trees
and buildings out, import class 2 (ground) only or run the
Ground Filter first.

`inside` (all tools with an edge): False = the curve, radius or
width is the outline of the full form and the slope lies outside
(default). True = the slope lies inside and meets the existing
terrain exactly at the curve.

`slope` (Wave, Pattern, Stamp): True = wave crests and tile rows
follow the contour lines, stamps face downhill; `angle` then
turns them further.

Route finds the path, smooths it (`smooth` 0-5) and, with a
gradient limit, grades the height profile so no part is steeper.
Connect the route to Absolute Path to build it into the terrain.

## Water

The water tools calculate on a fine raster (about 500 cells on
the longer side) but draw the results on your terrain: flow
lines and streams are smooth curves, the terrain is coloured
through its vertices, outlines and shorelines are interpolated
between raster points. Flow accumulation uses multiple flow
directions, which gives branching, natural patterns instead of
straight raster lines.

Connect `rivers` of River Network (or drawn curves) to Flow Lines
or Watershed: the water then follows the real rivers through
culverts, under bridges and across flat valley floors, where the
terrain model alone is a dam or a plain. `discharge` of River
Network is the mean flow of every river that enters the area
(FOEN, MQ-GWN-CH: modelled, natural flow, 1981-2000, catchments
of 3 to 500 km2). A flood is many times higher.

### Earthworks

`start` (a Button) begins in the Rhino viewport. Drag over
the terrain; hold Shift to smooth; type a number for the radius;
Enter or Done ends. A small window holds the tools, radius,
height, edge, a fixed height for Level, contour lines, undo and redo,
and shows cut and fill in m3 while you draw (yellow = taken away,
red = new). One pass of Raise or Dig changes the ground by exactly
`height` in the middle, a single click does the same.

The component keeps the strokes, not a mesh: change the terrain
upstream and they are drawn again on the new one. They are saved in
the Grasshopper file. `strokes_out` lists one text per stroke; cull or
mix them and connect them to `strokes` of another Earthworks for variants.
Coarse meshes are divided under the tool (`refine`). While you
work, the Grasshopper preview is off and the terrain in Rhino is
hidden; both come back at the end.

Point clouds work too: MURMELI makes a surface from the ground points
(`refine` sets its cell), the tools change that surface, and the
points move up or down with it. `objects` sets what trees and houses
do: 1 they move with the ground under them (default), 2 they stay
where they are, 3 they are removed where you dig or fill; 0 is for
scans of models, where every point is ground. True and False of older
files still work (1 and 0). The same tool is in the Rhino panel.

### Painted View

An atmospheric picture of the project as PNG, painted by MURMELI
itself, without a render engine. `view` 0 takes the Rhino viewport, 1 a
bird's-eye view, 2 a person standing at `eye` and looking at `look`.
`manner`: 0 soft light, 1 Segantini (threads of colour), 2 Kirchner
(planes of colour that follow the slopes, dark contours), 3 Turner,
watercolour of a blue morning, 4 Hodler (calm planes, blue contour,
long clouds), 5 woodblock, 6 Turner, red evening, 7 pencil, 8 point
cloud on black, 9 point cloud on white. The point clouds show the
scanned points of `trees` and `houses`, partly transparent, with edges
darkened by depth; `brush` sets the size of the points. `manner2`
takes a list of up to four more manners to mix in, `blend` their
shares (empty = equal). `blend_by`: 0 lays the paintings over each
other, 1 by distance, 2 by parts (land, trees and houses, sky), 3
mixes only the colours, 4 patches.

Results of the analyses can be painted in: a coloured mesh (Wetness
Index, slope, flood depth) in `paint_map` becomes a wash in the
pigment of the manner, or keeps its own colours with `map_colours`;
curves in `lines` (Flow Lines, rivers, contours) are drawn with the
brush. `line_share` makes them paler or bolder, `line_density` keeps
only a share of them, the long ones first, spread over the site.

`draw` adds analyses that the component works out itself; several are
possible, `draw_share` sets the strength of each: 1 hachures, 2
contours, 3 slope angle (classes from 30, 35, 40 and 45 degrees, or
your own in `slope_from`), 4 aspect, 5 hollows and ridges, 6 heights.
`draw_step` is the height between contours or rows of hachures.
Maps, lines and analyses are laid on at 75 % by default, so the
painting shows through; 1 is full strength.

`relief` sets how strongly light and shade model the ground;
2 helps on flat meadows. Water mirrors the land and the sky.
Light and shadow come from the sun (`sun_dir`, `sun_alt`; low sun = long
shadows). For mountains behind, connect a coarse terrain of the
surroundings to `around`; without it the edge fades into mist. In a
point cloud everything above the ground is painted as trees; houses as
meshes have sharper edges than houses as points. From afar a forest is
painted crown by crown, and houses from meshes (e.g.
swissBUILDINGS3D) get roofs, walls and fine edges; the classes 3 and
6 of swissSURFACE3D go to `trees` and `houses`. Try with `width` 1000,
then paint large; the strokes keep their size in the picture.

`palette` takes the path of an image (JPG, PNG): the picture gets its
colours, `palette_share` sets how far (default 0.75). Strokes and light
stay those of the manner.

### Painted Film

Connect `setup` of Painted View: manner, trees, houses, lines and
weather come from there. The film moves in three ways, which can be
combined:

- camera: along the curve `path` (with `above` metres over the
  ground), looking ahead or at `target`; without a path `move` 1 turns
  around the place, 2 moves towards it
- sun: with `day`, e.g. 21.6., it runs from `hours_from` to `hours_to`
- change: `states` (terrain), `map_states` (coloured meshes, e.g.
  `states` of Orthophoto) or `water_states`, spread over the length

`preview` paints one moment (`frame` 0 to 1). `run` needs a Boolean
Toggle: it paints picture after picture and writes an MP4 at the end.
Rhino is blocked while a picture is painted (about 5 to 25 seconds)
and free for half a second in between; toggle off or Esc pauses. A film
of 8 seconds has 64 pictures. This component runs in Grasshopper only,
not in the Rhino panel.

### Sun and Shade

Hours of sun per place for each date in `days`, and the shadows at
`moment`. `around` takes a coarse terrain of the surroundings: in
valleys the mountains decide. Trees let a part of the light `through`.
The position of the sun was compared with the astral library (largest
difference 0.002 degrees), the shadows with a direct calculation.

### Tree Finder

Finds the tops in the height above the ground and grows the crowns
from there. Best with 10 points per m2 or more (swissSURFACE3D has 15
to 25). In dense stands neighbouring crowns can merge: `split` parts
more or less. `bases` goes to `trees` of Painted View and Sun and
Shade.

### Run-Out

`start` takes points or closed curves around the release area. `kind`
0 is a debris flow after Perla (`friction`, `drag`), 1 rockfall with a
sliding friction. `houses` stand in the way, `forest` brakes rocks.
`show` colours the terrain by reach, speed or deposit. The model is
simple and not calibrated to an event: a study for designing, no
hazard map.

### Orthophoto in other years

Orthophoto (71) shows today by default. With `years`, e.g. 1880, 1930,
1980, 2020, it loads the same place in these years: `layer` 0 aerial
photos from 1926, 1 or 2 historical maps from 1844. The nearest year
that exists is taken, 0 means six years over the whole time. `year`
fades `mesh` between them, `states` gives one mesh per year for Painted
Film, `film` goes to Export Video. The early aerial photos do not cover
every place.

### Web Simulation

Opens the web tools of dennishaus.github.io in a window of Rhino (or
the web browser, `window` 0) and links them with Grasshopper:

| `site` | Tool | `until` | comes back |
|---|---|---|---|
| 0 | River Pulse | hours | terrain eroded and deposited, water |
| 1 | Groundwater | years | groundwater table, yield of springs |
| 2 | Debris Flow Simulator | seconds | terrain, flow depth |
| 3 | Released Rivers | years, up to 1000 | terrain, course of the river |
| 4 | Swiss LiDAR Viewer | | ponds (needs LV95) |
| 5 | Climate Data | years | rain and temperature per day (needs LV95) |
| 6 | Water Retention | mm of rain | water in hollows |

A small server on your own computer (127.0.0.1, with a random
address) shows the page, adds the link to it and passes terrain and
states on; the terrain does not leave the computer. The web tools
themselves are not changed. They need internet the first time and
are then kept for offline use; Swiss data always needs internet.

Coordinates: the terrain is sent in metres from its first cell and
the change in height moves your own mesh. LV95, shifted and local
models return exactly where they were, in any unit. If a model was
moved near 0, 0, give its LV95 place in `origin`: Groundwater,
LiDAR Viewer, Climate Data and Released Rivers then use the Swiss
data of that place. Without LV95, Groundwater calculates with even
ground and made-up weather. A place chosen in the window comes back
in LV95, minus `origin`.

The adapters are in `source/comp/web`, one file per tool.

## Soil, erosion and flood

These four Analysis components and Erosion in Design are
design-scale models: they compare variants and show where and
when things happen. They are not calibrated hazard assessments.
All of them colour your terrain and give smooth outlines.

- Wetness Index: ln(upstream area / slope). Quick and robust; it
  shows valley floors, hollows and the foot of slopes.
- Erosion Risk: A = R K LS C P in t/ha/yr. Defaults are Swiss
  means (R 1150, K 0.033, Schmidt et al. 2016). Connect the
  swissSURFACE3D import with all classes (coloured with
  SWISSIMAGE) to `surface` and its `classes`: trees and shrubs
  come from the vegetation height, buildings and water from the
  classes, meadow, open field and roads from the colours; with
  `origin` the swissTLM3D roads are added online. Buildings and
  roads hold no soil and drain their water. `cover` shows the
  land cover. Zones override the scan. Soil Water and Flood take
  the same `surface` for infiltration and roughness. Compare with the
  federal erosion risk map (BLW) through swisstopo SWISSIMAGE,
  layers 3 and 4 (farmland only).
- Soil Water: rain (or a measured series) in steps of 10 min.
  Saturated ground grows from the wettest places (TOPMODEL) and
  shrinks after the rain; where rain falls faster than the cover
  takes it, water runs off as well. Covers per zone: meadow,
  forest, field, garden/gravel, compacted soil, paved/roof. The
  runoff coefficient `coeff` goes into Water Accumulation.
- Flood: shallow water over the terrain (local inertial scheme
  with the weighting of de Almeida et al. 2012), with rain,
  infiltration and roughness per cover. Depth and speed over
  time; gauge points record depth and flow. The result is kept:
  moving `show` only changes the picture. On about 20'000 raster
  cells one hour of rain takes about a minute.
- Erosion (Design): water carries soil where the flow speeds up
  and leaves it where it slows down; slopes creep. Gives the
  terrain after the chosen years, states in between and the
  moved volumes. The default rates give losses of the same order
  as Erosion Risk (tenths of a mm per year on fields).

Typical chain: a design from the Design tab -> Soil Water ->
Water Accumulation with `coeff` -> Flood for a heavy rain ->
Erosion for the long term -> Deviation between states.

## Beyond the line

Five components draw terrain and water without the contour or
the shoreline as a fixed line:

- Hachures: rows of strokes between contour levels, each
  running straight down the slope; width after Lehmann (slope
  to 45 deg), flat ground stays white. `wedges` is one black
  mesh for plans and prints.
- Traces: particles run over the terrain (sheet flow, speed
  from slope and upstream water) and leave a point every
  `interval` minutes. Far apart = fast, dense = slow or
  standing. The cloud is coloured by time, `times` holds it.
- Bands: the rain is run again and again (light to heavy, dry
  to wet ground). The terrain is coloured by how often it is
  wet; `ever` and `always` are the envelope, `bands` the 25,
  50 and 75 % lines. Model 0 fills the ponds (seconds), model
  1 runs Flood (about 20 s per run on its coarse raster).
- Space-Time Stack: connect Erosion `states` and `years_out`,
  or Flood `states`, `state_times` and `state_edges`. Layers
  rise with time, edges become a skin, and `point` gives the
  history of one place.
- Displacement: two scans of the same slope; for a grid of
  places the relief around each is found again in the second
  scan (normalised cross-correlation on the relief minus its
  trend). Arrows, vectors and the second scan coloured by the
  movement. Tested on a synthetic slide of 4 m: recovered
  within 0.2 m.

## Site plans, rain and charts

- Site Plan: connect the terrain or draw an area, plus `origin`
  (LV95 of the model origin; not needed in LV95). `source` 0 reads
  the swisstopo base map vector tiles (swissTLM3D, buildings of
  the official survey, zoom 14, about 0.4 m), 1 OpenStreetMap
  (Overpass), 2 swisstopo with OpenStreetMap for the classes
  swisstopo has nothing of. Roads, paths, rail and streams are
  drawn at their width, tunnels left out. Coordinates go through
  the full WGS84 to LV95 transformation (a few cm). In Rhino the
  pieces of a class are merged across tile edges; `bake` writes
  one layer per class with colour, outlines and solid hatches.
  The data is kept until the area or the source changes.
- Wetness over Time: daily precipitation of a MeteoSwiss station
  (`station`, e.g. SMA, THU), a CSV (`table`) or a list, run
  through a daily TOPMODEL balance. Share of days saturated per
  place, saturated share and runoff per day; `compare` runs a
  design through the same days and shows the difference.
  `states` gives one mesh per week, month or year; `film` the
  daily wetness for Export Video (the video shows the date).
- Chart: any list of numbers as bars, line or area next to the
  plans; dates can be summed or averaged per week, month, year.

## Video

Traces, Flow Lines, Flood, Erosion, Hachures and Wetness over
Time have a `film` output: everything they show over time,
worked out once. Connect
one or more films (layers in order) to Export Video, with the
terrain underneath. Each film is stretched over the video.

- `view` 0: from the top at a true scale; 1: perspective from a
  Named View (`camera`), the Perspective viewport, or a default
  view from the south-west. The camera does not move.
- Without pressing `export` it renders one still (`frame`, 0-1) as
  PNG to `preview`; `export` renders the MP4 (H.264, ffmpeg from
  the imageio-ffmpeg package), `png` also keeps every frame.
- Traces: particles with fading tails (`tail` minutes, 0 = the
  points pile up), ochre where slow, indigo where fast.
- Flow Lines: `motion` 0 the lines grow downhill, 1 dashes run
  along them.
- Flood: water depth every 5 minutes, blended in between.
- Erosion: the change over the years (vermilion worn, indigo
  deposited).
- Hachures: engraved row by row from the top, or, with
  `states` and `times` (e.g. from Erosion), redrawn on every
  state with a cross-fade.

Render times in the tests (2 cores): 5 s of a single film at
960 px in 5 to 30 s; flood with 600 traces, 8 s at 1280 px, in
about 2 minutes.

## Print

Print Tiles cuts the model into tiles that fit the printer
(default 245 x 245 x 245 mm) at the chosen scale, every tile as a
positive and as a mould (negative, flat side down, with a 15 mm
rim). Base 10 mm. Tiles share their edges exactly. Each tile sits
on its own plate: positives in a row, moulds in a second row in
front.

## Plans

Export PDF draws a plan from above at a true scale: set the
paper, the scale or an area curve, the rest is worked out (the
scale rounds to 1:100, 200, 250, 500, 1000 ...). `render` gives
a top view with colours and hillshade, curves on top; off, the
meshes become contour lines. The file name holds the content
and the scale, e.g. `terrain_render_1-500_A3.pdf`. `frame` shows
the sheet in the model before exporting.

Print Check tests meshes before printing and can repair them
(quick fix or Rhino 8 ShrinkWrap).

Export G-code slices the tiles and writes one .gcode file per tile,
centred on the bed: 2 walls (`walls`), solid bottom and top, 15 %
infill, 0.4 mm nozzle, 0.2 mm layers. `material` 0 is PLA (215 / 60 C),
1 PETG (240 / 80 C). `brim` holds the corners of large tiles down,
without it one loop around the tile starts the flow. Presets: Prusa
MK4, Prusa MK3S, Bambu Lab X1/P1, Bambu Lab A1 (print from the SD
card). A tile that does not fit is not written: set `px` and `py` of
Print Tiles about 10 mm smaller than the bed. Tiles have no overhangs,
so no supports are needed. Stay at the printer for the first layer of
the first print; `start` and `end` take your own G-code.

Mesh to df hands a terrain to Docofossor and takes its result back
(`df_in`). A df is always a full rectangle: cut the terrain to one with
Mesh Clipper first, else the cells outside take the height of the
edge.

### Changes to earlier 1.0 beta files

Point z-Value Max and Min are now Point z Range, Shift Z to Zero is
`mode` 3 of Shift to Zero, the sun of Slope Analysis is in Sun and
Shade, Time Travel is in Orthophoto. Files with the old components
keep working, the code is saved in them.

## Changing the code

The scripts are built from `source/` (`assemble.py` writes them
to `scripts/`): the shared
modules in `source/lib` (base, edit, tri, ana, hydro, solid, stl,
reg, slicer, hydro2) and one file pair per component in `source/comp`.
Change the source, then in `source/` run

```
python assemble.py
cd userobjects
python smoke.py ../../scripts
python build_uo.py ../.. ../../UserObjects "<template.ghuser>"
python build_uo.py ../.. ../../UserObjects_white "<template.ghuser>" png_24w
python build_installer.py ../.. "<template.ghuser>"
```

The template is any Rhino 8 Python 3 user object (only its
editor window settings are reused). `build_installer.py` packs
all user objects into `MURMELI_1.0_Installer.ghuser` (renamed
to `MURMELI_1.0_beta_Installer.ghuser` for this release); the
installer code is `source/comp/installer_main.py`.

The documentation PDF is built from the scripts and icons with
`python source/doc/make_docs.py <package> Documentation.pdf`;
`<package>` is the folder with `source/`, `scripts/`,
`installer/` and `icons/png_48/`.

## Source code archive

[`MURMELI_1.0_beta_Source.pdf`](MURMELI_1.0_beta_Source.pdf): the source code of all components on 136 A3 pages (6 pt, two columns), every file once, with a SHA-256 fingerprint of every built script. Made with `source/userobjects/source_pdf.py`.

## Credits

Developed at the Chair of Landscape Architecture of Martina Voser and the LVML, Institute for Landscape and Urban Studies, ETH Zürich.

- Version 1.0: Dennis Häusler
- Up to version 0.9: Dennis Häusler, Nathan Loretan and Matthias Vollmer

Claude (Anthropic) and ChatGPT (OpenAI) were used for coding.

Copyright ETH Zurich, [MIT license](../LICENSE).

Based on the ideas of:

- [Docofossor](https://github.com/dbt-ethz/docofossor) by Mathias Bernhard and Ilmar Hurkxkens (Digital Building Technologies and Chair of Landscape Architecture of Christophe Girot, ETH Zürich, MIT license): the relative and absolute terrain operations 41 to 46 follow its 'form' and 'level', and Mesh to df writes its distance field.
- [Landform Brush](https://zihaozhang.cc/tools/landform-brush/) by Zihao Zhang (City College of New York): shaping terrain by hand in the Rhino viewport, the inspiration for Earthworks (81). MURMELI uses its own code.

## Examples

Six Grasshopper files in [`examples`](examples), each starting from the swisstopo map, so no own geometry is needed to begin:

1. **Site model and plan**: Download, Import XYZ, Site Plan, Orthophoto, Contours, Hachures, Slope Analysis, Overlay
2. **Water on the terrain**: Flow Lines, Watershed, Wetness Index, Flood, Wetness over Time, Legend, Export Video
3. **Erosion**: Erosion Risk, Erosion, Hachures with fields, Section of all states, Space-Time Stack, Export Video
4. **River and floodplain**: River Network, Flood with a river inflow, Currents, Flood Levels, Export Video
5. **Designing in time**: Relative Area, Phases, Space to Be Filled, Adjust, Site Plan, Growth, Export Video
6. **River in the window**: River Network, Web Simulation (River Pulse), Section of states, Space-Time Stack, Export Video

Press 'browse', draw an area on the map, press 'download'. Notes on the canvas say where to set a curve or point. Values sit in Panels and can be edited; True/False in a Panel works as a switch.
