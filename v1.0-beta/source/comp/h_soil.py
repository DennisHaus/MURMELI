"""
MURMELI 3b Temporal Analysis - WETNESS EVENT
Rhino 8 Grasshopper Script component (Python 3)

(formerly Soil Water) One of three Wetness tools: Wetness
Index (where, no rain), Wetness Event (one rain, hours) and
Wetness over Time (a real period, days to years).

A rain event on the terrain, step by step: how much soaks in,
how much runs off, and where the ground becomes saturated.
Saturation follows the wetness index (TOPMODEL: wet places fill
up first, the saturated area grows during the rain and shrinks
afterwards); where rain falls faster than the ground can take
it, water runs off as well (paved, compacted). Covers per zone.
The runoff coefficient 'coeff' goes into Water Accumulation.

INPUTS
  terrain     List Access, GeometryBase   mesh, Brep or cloud
  rain        float  rain in mm (default 50)
  hours       float  duration of the rain (default 2)
  storm       int    0 even, 1 thunderstorm peak (default 1)
  series      List Access, float  own rain per step in mm
  step        float  time step in minutes (default 10)
  after       float  hours after the rain (default 24)
  depth       float  soil depth in m (default 0.6)
  state       int    soil before the rain: 0 dry, 1 normal,
                     2 wet (default 1)
  surface     List Access, GeometryBase   classified scan:
                     cover from the scan (optional)
  classes     List Access, int   LAS class of every point
  cover       int    cover without scan or zones (default 0)
  zones       List Access, Curve   areas with another cover
  zone_cover  List Access, int  cover for every zone
  show        float  time to show in hours (default: end of rain)
  cell        float  raster size (0 = auto)
  min_depth   float  depth of a pond (default: auto,
                     4 x terrain roughness, min. 1 cm)
OUTPUTS
  mesh, wet_zones, times, saturated, runoff, total, coeff,
  legend, info
"""
