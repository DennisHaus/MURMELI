"""
MURMELI 2 Tools - SWITCH MESH > DF
Rhino 8 Grasshopper Script component (Python 3)

Converts a terrain (mesh, Brep, point cloud) into Docofossor's
distance field list (df), to keep modelling in Docofossor.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  res      float  cell size in model units (0 = auto)
OUTPUTS
  df, nc, nr, mesh, info
"""
