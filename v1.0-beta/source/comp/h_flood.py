"""
MURMELI 3b Temporal Analysis - FLOOD
Rhino 8 Grasshopper Script component (Python 3)

Heavy rain on the terrain, simulated over time as shallow water
flowing across the surface (local inertial scheme): where water
runs, how deep and how fast, where it gathers and when. Covers
per zone set infiltration and roughness. Move 'show' to look at
any moment: the simulation is kept, only the picture changes.
A river can enter the site: an 'inflow' curve across the
channel and its 'discharge'. 'field' gives the flow to
Currents, which draws it as streamlines.

INPUTS
  terrain     List Access, GeometryBase   mesh, Brep or cloud
  rain        float  rain in mm (default 50)
  hours       float  duration of the rain (default 1)
  storm       int    0 even, 1 thunderstorm peak (default 1)
  series      List Access, float  own rain per 5 min in mm
  after       float  hours after the rain (default 1)
  surface     List Access, GeometryBase   classified scan:
                     cover from the scan (optional)
  classes     List Access, int   LAS class of every point
  cover       int    cover without scan or zones (default 0)
  zones       List Access, Curve   areas with another cover
  zone_cover  List Access, int  cover for every zone
  gauges      List Access, Point3d   points for depth over time
  show        float  time to show in hours (default -1 = maximum)
  cell        float  raster size (0 = auto)
  inflow      List Access, Curve   where a river enters
  discharge   List Access, float   river flow in m3/s
OUTPUTS
  mesh, water, depth_max, speed_max, times, gauge, balance,
  states, state_times, state_edges, film, field, legend, info
"""
