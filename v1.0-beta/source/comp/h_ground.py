"""
MURMELI 2 Tools - GROUND FILTER
Rhino 8 Grasshopper Script component (Python 3)

Separates the ground from vegetation, buildings and other objects
in point clouds that have no classes (scans, older or foreign
data). Morphological filter: the lowest points are opened with
growing windows; what sticks out more than the terrain slope
allows is not ground.

INPUTS
  cloud   List Access, GeometryBase   point cloud(s)
  cell    float  cell size in m (default 1)
  window  float  largest object to remove in m, e.g. the
                 biggest building (default 20)
  slope   float  steepest terrain slope, 0.15 = 15 % (default)
  dh      float  height tolerance in m (default 0.3)
OUTPUTS
  ground, other, classes, info
"""
