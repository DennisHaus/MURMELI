"""
MURMELI 2 Tools - CLOUD > MESH
Rhino 8 Grasshopper Script component (Python 3)

Builds a terrain mesh from a point cloud. Unlike a plain
Delaunay mesh of all points, it thins the points evenly, skips
long triangles across gaps and keeps the mesh light. For a
terrain model (DTM) import only class 2 (ground), or run the
Ground Filter first.
  mode 0  grid: regular quad mesh, mean height per cell, small
          holes filled. Best for analysis and 3D printing.
  mode 1  TIN: triangles through the lowest point per cell.
          Keeps breaklines and detail.

INPUTS
  cloud     List Access, GeometryBase   point cloud(s)
  mode      int    0 grid (default), 1 TIN
  cell      float  cell size in model units (0 = auto)
  fill      int    grid: fill holes up to n cells (default 3)
  max_edge  float  TIN: longest triangle edge (0 = 3 x cell)
  colors    bool   vertex colours from the cloud (default True)
OUTPUTS
  mesh, count, info
"""
