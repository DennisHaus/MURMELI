"""
MURMELI 4a Spatial Design - PATTERN
Rhino 8 Grasshopper Script component (Python 3)

Repeats a small topographic structure (sample) across a region
like a texture on a canvas, and adds it to the terrain. The
sample can be scaled in x, y and z separately, rotated and
mirrored. Works directly on point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  sample   List Access, GeometryBase   small 3D topography
  crv      List Access, Curve          closed outline(s)
  sx, sy, sz  float  scale per axis (default 1)
  angle    float  rotation in degrees (default 0)
  slope    bool   rows follow the contours (default False)
  mirror   int    0 no, 1 x, 2 y, 3 x and y
  wrap     int    0 repeat, 1 mirror repeat (seamless),
                  2 brick (every second row shifted), 3 once
  origin   Point3d  where the first tile starts (optional)
  base     int    0 lowest, 1 mean, 2 highest = zero height
  s        float  transition at the outline (default 0)
  inside   bool   transition inside the curve (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, info
"""
