"""
MURMELI 2 Tools - MESH > CLOUD
Rhino 8 Grasshopper Script component (Python 3)

Turns meshes (or Breps) into a point cloud, the reverse of
Cloud to Mesh. Vertex colours carry over, interpolated across
the faces. Use it to merge a designed terrain with scans, to
send a design to the Export Cloud component, or to feed tools
that work on clouds.
  mode 0  grid: one point per grid cell, seen from above, like
          an airborne scan. Clean and even, for terrain.
  mode 1  surface: points spread evenly over every face, walls
          and overhangs included, like a terrestrial scan.

INPUTS
  mesh     List Access, GeometryBase   meshes or Breps
  mode     int    0 grid (default), 1 surface
  spacing  float  point spacing in model units (0 = auto)
  colors   bool   vertex colours onto the points (default True)
OUTPUTS
  cloud, count, info
"""
