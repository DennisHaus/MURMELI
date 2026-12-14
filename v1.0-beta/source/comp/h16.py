"""
MURMELI 3a Spatial Analysis - CONTOUR LINES SIMPLE
Rhino 8 Grasshopper Script component (Python 3)

Contour lines of a terrain at a set height step, split into
minor and major lines.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  step     float  height step (default: 20 lines)
  base     float  reference height (default 0)
  major    int    every n-th line is major (default 5)
OUTPUTS
  minor, majors, heights, info
"""
