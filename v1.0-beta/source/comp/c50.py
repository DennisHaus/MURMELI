"""
MURMELI 4a Spatial Design - ROUTE
Rhino 8 Grasshopper Script component (Python 3)

Finds the easiest route across the terrain between two points:
short, but avoiding steep slopes. Optionally with a maximum
gradient (e.g. 6 % for accessible paths): where the terrain is
steeper, the route winds across the slope (serpentines). Also
with obstacles. Works on
point clouds and meshes, the terrain is not changed.

INPUTS
  terrain    List Access, GeometryBase   point cloud or mesh
  start      Point3d  start point
  end        Point3d  end point
  f          float  slope weight (default 10, 0 = shortest)
  grade      float  gradient in % (0 = no limit)
  obstacles  List Access, Curve   closed curves to avoid
  cell       float  grid size in model units (0 = auto)
  smooth   int    smoothing of the route 0-5 (default 3)
OUTPUTS
  route, length, max_slope, mean_slope, slopes, info
"""
