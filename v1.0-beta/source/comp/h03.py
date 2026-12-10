"""
MURMELI 1 Import - SWISSALTI3D XYZ
Rhino 8 Grasshopper Script component (Python 3)

Reads elevation models as .xyz text files (x y z per line,
separated by spaces, tabs, commas or semicolons), e.g.
swissALTI3D. Header lines are skipped automatically. Regular
grids are thinned evenly (every k-th row and column), so the
mesh still works. Optionally coloured with the SWISSIMAGE
orthophoto.

INPUTS
  path    List Access, str   .xyz file(s)
  pct     float  share of points in % (default 0.1)
  origin  Point3d  point moved to 0/0/0 (optional)
  build   bool   also build a mesh (default True)
  ortho   bool   colour with the orthophoto (default False)
  pixel   float  orthophoto pixel size in m (default 0.25)
OUTPUTS
  cloud, mesh, shift, info
"""
