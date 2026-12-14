"""
MURMELI 4a Spatial Design - NOISE
Rhino 8 Grasshopper Script component (Python 3)

Adds an irregular, natural-looking relief (Perlin noise) to the
terrain, inside closed curves or everywhere. Works directly on
point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  crv      List Access, Curve          closed boundaries (optional)
  wl       float  wavelength (default 16 m)
  a        float  amplitude (default 1 m)
  s        float  transition at the boundary (default 8 m)
  octaves  int    detail layers 1-6 (default 1)
  seed     int    random seed (default 1)
  inside   bool   transition inside the curve (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, info
"""
