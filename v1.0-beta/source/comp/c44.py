"""
MURMELI 4a Spatial Design - ABSOLUTE POINT
Rhino 8 Grasshopper Script component (Python 3)

Sets the terrain to the height of a point (Docofossor 'level'),
e.g. a platform or a pit, and connects it to the existing
terrain with an embankment of the given slope. Works directly on
point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  pt       List Access, Point3d        level point(s); z = level
  r        float  radius of the level (default 0)
  sa       float  embankment slope in degrees (default 33)
  d        float  max. reach of the embankment (0 = unlimited)
  mode     int    0 cut and fill, 1 cut only, 2 fill only
  inside   bool   embankment inside r (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, info
"""
