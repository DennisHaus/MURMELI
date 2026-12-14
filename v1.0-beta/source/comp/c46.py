"""
MURMELI 4a Spatial Design - ABSOLUTE SURFACE
Rhino 8 Grasshopper Script component (Python 3)

Sets the terrain to a design surface (Docofossor 'level'), e.g.
a sports field, a road or a modelled landform, and connects it
to the existing terrain with an embankment. Works directly on
point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  srf      List Access, GeometryBase   design surface(s) or mesh
  sa       float  embankment slope in degrees (default 33)
  d        float  max. reach of the embankment (0 = unlimited)
  mode     int    0 cut and fill, 1 cut only, 2 fill only
  inside   bool   embankment inside the surface (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, cut, fill, net, info
"""
