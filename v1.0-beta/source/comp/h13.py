"""
MURMELI 2 Tools - SHIFT Z TO ZERO
Rhino 8 Grasshopper Script component (Python 3)

Moves each object down (or up) so that its lowest point sits at
a target height, e.g. to lay 3D print parts on the build plate.
Optionally splits meshes into their separate parts first.

INPUTS
  geo    List Access, GeometryBase   meshes, Breps, clouds
  z      float  target height (default 0)
  split  bool   split meshes into separate parts (default False)
OUTPUTS
  moved, info
"""
