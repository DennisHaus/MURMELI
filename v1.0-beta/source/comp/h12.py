"""
MURMELI 2 Tools - SHIFT TO ZERO
Rhino 8 Grasshopper Script component (Python 3)

Moves geometry to the origin: all of it together, so that its
centre or corner lies at 0/0/0, or every object on its own down
to a height, e.g. to lay 3D print parts on the build plate.
Returns the vector used, so other geometry can follow.

INPUTS
  geo    List Access, GeometryBase   point clouds, points,
                                     meshes, Breps, curves
  mode   int    0 centre of the bounding box (default),
                1 mean of the points, 2 lower left corner,
                3 each object down to 'height'
  z      bool   mode 0 to 2: also move in z (default True)
  height float  mode 3: height of the lowest point (default 0)
  split  bool   mode 3: split meshes into separate parts first
                (default False)
OUTPUTS
  moved, vector, info
"""
