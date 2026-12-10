"""
MURMELI 3 Analysis - WATER FLOW LINES
Rhino 8 Grasshopper Script component (Python 3)

Traces where surface water runs: many smooth flow lines that
follow the steepest descent of the terrain, from start points or
from evenly spread points, and the stream network where flow
concentrates. Lines end at the terrain edge or in a depression
where water collects. The terrain is coloured by flow
accumulation (multiple flow directions).

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  seeds      List Access, Point3d   start points (optional)
  spacing    float  distance between automatic start points
                    (default: 60 along the longer side)
  stream     float  upstream area in m2 for streams (0 = auto)
  cell       float  raster size (0 = auto)
  min_depth  float  min. depth of a depression (default 1 cm)
  motion     int    film: 0 lines grow downhill (default),
                    1 dashes run along the lines
OUTPUTS
  lines, ends, lengths, drops, streams, mesh, blue, film,
  legend, info
"""
