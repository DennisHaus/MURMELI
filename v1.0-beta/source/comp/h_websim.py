"""
MURMELI 3b Temporal Analysis - WEB SIMULATION
Rhino 8 Grasshopper Script component (Python 3)

River Pulse (dennishaus.github.io/riverpulse) in a window beside
Grasshopper: the river erodes its banks and leaves gravel
elsewhere. Your terrain goes there by itself, with inflow, walls
and bank protection, and a stack of states comes back: your own
mesh, moved where the river changed it, at the same place to the
millimetre. Change the terrain and the river runs again. In the
window you can also draw, change settings and send what you see,
or choose any Swiss river on the map; it comes back in LV95.
Exploratory, not calibrated: for comparing designs, not for
flood protection. 'site' opens the other web tools to look at.

INPUTS
  browse     bool   True opens the window
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  inflow     List Access, GeometryBase   where the river enters:
                    line across it, or point
  discharge  float  normal flow in m3/s (0 = from the size)
  peak       float  flood peak in m3/s (0 = from the size)
  flood_h    float  duration of a flood in hours (default 24)
  run        bool   True = simulate and bring the states back
  hours      float  simulated river time (0 = 3 x flood_h)
  count      int    number of states (default 12)
  solids     List Access, GeometryBase   walls, groynes, blocks
                    as closed meshes or Breps
  protect    List Access, Curve   protected banks
  cell       float  cell of the simulation (0 = automatic)
  origin     Point3d  LV95 origin for rivers chosen on the map
  window     int    1 window (default), 2 always on top,
                    0 web browser
  site       int    0 River Pulse, 1 Groundwater, 2 Debris Flow,
                    3 Released Rivers, 4 LiDAR Viewer,
                    5 Climate Data, 6 Water Retention
OUTPUTS
  states, times, banks, limits, wet_share, change, eroded,
  deposited, film, field, legend, shift, info
"""
