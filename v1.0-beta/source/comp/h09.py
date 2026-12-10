"""
MURMELI 2 Tools - POINT THINNER
Rhino 8 Grasshopper Script component (Python 3)

Reduces a point cloud to a share or a number of points, at
random (repeatable with 'seed') or evenly by a grid.

INPUTS
  cloud  List Access, GeometryBase   point cloud(s) or points
  pct    float  share to keep in % (default 50)
  n      int    number of points to keep (overrides pct)
  mode   int    0 random (default), 1 even (one point per cell)
  seed   int    random seed (default 1)
OUTPUTS
  cloud_out, count, info
"""
