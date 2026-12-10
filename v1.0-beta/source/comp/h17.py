"""
MURMELI 3 Analysis - CONTOURS
Rhino 8 Grasshopper Script component (Python 3)

Contour lines, joined into continuous curves and split into
minor and major lines. Smoothed by default (smooth = 0 gives
the raw cut), optionally simplified (fewer segments), e.g. for
laser cutting and drawings.

INPUTS
  terrain   List Access, GeometryBase   mesh, Brep or cloud
  step      float  height step (default: 20 lines)
  base      float  reference height (default 0)
  major     int    every n-th line is major (default 5)
  smooth    float  smoothing passes 0-20 (default 3)
  simplify  float  max. deviation for simplifying (0 = off)
OUTPUTS
  minor, majors, heights, info
"""
