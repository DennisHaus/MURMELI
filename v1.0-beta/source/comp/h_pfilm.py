"""
MURMELI 5 Export - PAINTED FILM
Rhino 8 Grasshopper Script component (Python 3)

Painted View as a film: the camera flies along a curve, turns
around the place or moves towards it, the sun goes from morning
to evening, the terrain, its map or the water change from state
to state. The manner and all its settings come from Painted
View by the wire 'setup'. The pictures are painted one by one;
Rhino stays usable in between, and with the toggle 'run' off
the work pauses.

INPUTS
  setup     str    'setup' of Painted View
  path      Curve  way of the camera (optional)
  target    List Access, GeometryBase   a point the camera
                   looks at, or a curve for the look (optional)
  above     float  height of the camera above the ground in m
                   (empty = the height of the curve)
  move      int    without 'path': 0 stands still (default), 1
                   turns around the place, 2 moves towards it
  amount    float  1: degrees (default 60), 2: share of the
                   way (default 0.3)
  day       str    date for the course of the sun, e.g. 21.6.
                   (empty = the sun of Painted View)
  hours_from  float  first hour (default 7)
  hours_to  float  last hour (default 19)
  states    List Access, GeometryBase   the terrain over time
  map_states  List Access, GeometryBase   coloured meshes over
                   time, painted into the ground
  water_states  List Access, GeometryBase   water over time, one
                   mesh for each state
  seconds   float  length of the film (default 8)
  rate      float  painted pictures per second (default 8)
  width     int    width in pixels (default 1280)
  folder    str    target folder (default Desktop)
  name      str    file name (default from the manner)
  frame     float  moment of the 'preview', 0 to 1 (default 0)
  preview   bool   Button: paint only this moment
  run       bool   Toggle: paint the film, off = pause
OUTPUTS
  file, picture, camera, info
"""
