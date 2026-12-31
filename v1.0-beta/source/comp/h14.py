"""
MURMELI 2 Tools - MESH TO DF
Rhino 8 Grasshopper Script component (Python 3)

The bridge to Docofossor, both ways: a terrain (mesh, Brep or
ground points) becomes Docofossor's distance field list (df),
and a df from Docofossor ('df_in') becomes a mesh again. The
coordinates stay the same.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  res      float  cell size in model units (0 = auto)
  df_in    List Access, float   a df of Docofossor, back into a
                  mesh (optional)
OUTPUTS
  df, nc, nr, mesh, mesh_back, info
"""
