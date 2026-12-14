"""
MURMELI 4a Spatial Design - WAVE
Rhino 8 Grasshopper Script component (Python 3)

Adds parallel waves (sine) to the terrain, inside closed curves
or everywhere, e.g. for furrows, terraces or dune fields. The
crests run in a fixed direction or, with slope = True, follow the
contour lines (perpendicular to the slope). Works directly on
point clouds and meshes; coarse meshes are refined.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  crv      List Access, Curve          closed boundaries (optional)
  wl       float  wavelength (default 16 m)
  a        float  amplitude (default 1 m)
  s        float  transition at the boundary (default 8 m)
  angle    float  direction of the crests in degrees (default 0)
  slope    bool   crests follow the contours (default False)
  inside   bool   transition inside the curve (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, info
"""
