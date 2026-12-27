"""
MURMELI 3b Temporal Analysis - WEB SIMULATION
Rhino 8 Grasshopper Script component (Python 3)

The web tools of dennishaus.github.io in a window beside
Grasshopper, linked with your model. The terrain goes there by
itself; a stack of states comes back: your own mesh at the same
place, moved where the simulation changed it. 'site' chooses:
River Pulse (a river erodes its banks), Groundwater (springs,
drought), Debris Flow, Released Rivers (1000 years without
banks), Swiss LiDAR Viewer (ponds), Climate Data (rain and
temperature as a table), Water Retention (rain in hollows).
All work in LV95; all but LiDAR Viewer and Climate Data also
anywhere else. For comparing designs, not for hazard or
engineering work.

INPUTS
  browse     bool   True opens the window
  site       int    0 River Pulse, 1 Groundwater, 2 Debris Flow,
                    3 Released Rivers, 4 LiDAR Viewer,
                    5 Climate Data, 6 Water Retention
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  run        bool   True = simulate and bring the states back
  until      float  how far: hours, years, seconds or mm of rain,
                    depending on 'site' (0 = automatic)
  count      int    number of states (default 12)
  inflow     List Access, GeometryBase   where the river enters
                    (line or point); Debris Flow: start zone
  outflow    List Access, GeometryBase   where it leaves
                    (Released Rivers)
  discharge  List Access, float   normal flow in m3/s
  peak       float  flood peak in m3/s (River Pulse)
  flood_h    float  duration of a flood in hours (default 24)
  volume     float  material of a debris flow in m3 (default 7000)
  intakes    List Access, Point3d   spring intakes (Groundwater)
  solids     List Access, GeometryBase   walls, dams, blocks
  protect    List Access, Curve   lines the river cannot cross
  cell       float  cell of the simulation (0 = automatic)
  origin     Point3d  LV95 coordinates of the model origin
  window     int    1 window (default), 2 always on top,
                    0 web browser
OUTPUTS
  states, water, times, banks, limits, wet_share, change, eroded,
  deposited, film, field, table, csv, legend, shift, info
"""
