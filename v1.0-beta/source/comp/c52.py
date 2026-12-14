"""
MURMELI 4a Spatial Design - STAMP
Rhino 8 Grasshopper Script component (Python 3)

Places single copies of a small topographic structure (sample)
on the terrain: at given points, or spread over a region with a
set distance between them (grid, hex or random). Each copy can
be scaled in x, y and z, rotated, mirrored and varied at random.
Works directly on point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  sample   List Access, GeometryBase   small 3D topography
  pts      List Access, Point3d   stamp positions (optional)
  crv      List Access, Curve     region for automatic spreading
  dist     float  distance between stamps (default: sample size)
  layout   int    0 grid, 1 hex, 2 random (default 1)
  sx, sy, sz  float  scale per axis (default 1)
  angle    float  rotation in degrees (default 0)
  slope    bool   each stamp faces downhill (default False)
  vary_rot float  random extra rotation, +/- degrees (default 0)
  vary_s   float  random size variation 0-1 (default 0)
  mirror   int    0 no, 1 x, 2 y, 3 x and y
  base     int    0 lowest, 1 mean, 2 highest = zero height
  edge     float  soft edge of each stamp 0-0.5 (default 0.15)
  combine  int    0 add, 1 keep highest, 2 keep lowest
  seed     int    random seed (default 1)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, centers, info
"""
