"""
MURMELI 2 Tools - SHIFT TO ZERO
Rhino 8 Grasshopper Script component (Python 3)

Moves geometry so that its centre lies at 0/0/0, and returns the
vector used, so other geometry can be moved the same way.

INPUTS
  geo    List Access, GeometryBase   point clouds, points,
                                     meshes, Breps, curves
  mode   int    0 centre of the bounding box (default),
                1 mean of the points, 2 lower left corner
  z      bool   also move in z (default True)
OUTPUTS
  moved, vector, info
"""
