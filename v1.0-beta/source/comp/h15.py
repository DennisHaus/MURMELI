"""
MURMELI 2 Tools - SWITCH MESH > BREP
Rhino 8 Grasshopper Script component (Python 3)

Converts meshes into Breps for solid modelling. Closed meshes
become closed solids. Coplanar faces can be merged, which makes
the Brep much lighter.

INPUTS
  mesh    List Access, GeometryBase   mesh(es)
  merge   bool   merge coplanar faces (default True)
OUTPUTS
  brep, solid, info
"""
