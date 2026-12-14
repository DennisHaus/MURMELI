"""
MURMELI 4a Spatial Design - SMOOTH
Rhino 8 Grasshopper Script component (Python 3)

Smooths the terrain, inside closed curves or everywhere, e.g. to
soften edited forms or to remove noise from scans. Works
directly on point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  crv      List Access, Curve          closed boundaries (optional)
  r        float  smoothing radius (default 2 m)
  k        float  strength 0-1 (default 1)
  s        float  transition at the boundary (default 2 m)
  inside   bool   transition inside the curve (default False)
OUTPUTS
  result, cut, fill, net, info
"""
