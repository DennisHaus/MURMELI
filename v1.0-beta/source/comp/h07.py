"""
MURMELI 2 Tools - ADVANCED MESH FLIPPER
Rhino 8 Grasshopper Script component (Python 3)

Makes a mesh face downwards (or upwards), whatever its input
orientation: used to turn a terrain into a formwork. The
direction is judged by the area-weighted face normals.

INPUTS
  mesh   List Access, GeometryBase   mesh(es) or Breps
  up     bool   False = face down (default), True = face up
OUTPUTS
  mesh_out, flipped, info
"""
