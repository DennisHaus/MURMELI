"""
MURMELI 2 Tools - ADVANCED MESH CLIPPER
Rhino 8 Grasshopper Script component (Python 3)

Clips a terrain mesh with an outline in plan and closes it to a
solid with vertical walls and a flat bottom, e.g. for 3D prints
and formworks. The outline can be any closed curve (also
concave or rotated) or a box, Brep or mesh, whose outline in
plan is used. Also returns the part outside.

INPUTS
  mesh    List Access, GeometryBase   terrain mesh(es), Breps
  clip    List Access, GeometryBase   closed curve(s), box,
                                      Brep or mesh
  base    float  height of the bottom (optional)
  thick   float  thickness below the lowest point, used when
                 'base' is empty (default 5 % of the size)
  solid   bool   close to a solid (default True)
OUTPUTS
  clipped, surface, outside, volume, info
"""
