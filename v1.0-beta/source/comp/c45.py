"""
MURMELI 4a Spatial Design - ABSOLUTE PATH
Rhino 8 Grasshopper Script component (Python 3)

Levels a path along a 3D curve (Docofossor 'level'): the curve's
own height becomes the terrain height over the width w, and an
embankment connects it to the existing terrain. Works directly on
point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  crv      List Access, Curve          3D path curve(s)
  w        float  width of the level path (default 2 m)
  sa       float  embankment slope in degrees (default 33)
  d        float  max. reach of the embankment (0 = unlimited)
  mode     int    0 cut and fill, 1 cut only, 2 fill only
  inside   bool   embankment inside w (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, info
"""
