"""
MURMELI 3a Spatial Analysis - VIEWSHED
Rhino 8 Grasshopper Script component (Python 3)

What can be seen from one or more viewpoints at eye height,
with the terrain and optional buildings or trees blocking the
view. Also the visible area and its outlines.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  viewpoint  List Access, Point3d   viewpoints (in plan; the
                                    height is taken from the
                                    terrain)
  eye        float  eye height in m (default 1.6)
  target     float  height of what must be seen, in m (default
                    0 = the ground itself)
  radius     float  max. view distance in model units (0 = all)
  obstacles  List Access, GeometryBase   buildings, trees
  cell       float  raster size (0 = auto)
OUTPUTS
  mesh, visible_crv, visible_area, count, info
"""
