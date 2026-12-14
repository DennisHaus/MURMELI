"""
MURMELI 4a Spatial Design - DRAPE
Rhino 8 Grasshopper Script component (Python 3)

Places a designed form (e.g. a folded surface from Crane, a
landform modelled elsewhere) onto the terrain and merges it into
a new topography. The form keeps its own shape: its height above
its lowest point is added to the terrain below it. Unlike Pattern
and Stamp, the form is used once, at its own position and size.
Works directly on point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  geo      List Access, GeometryBase   form: mesh, Brep, SubD
  factor   float  height factor of the form (default 1)
  mode     int    0 lift in z (default), 1 along the terrain
                  normal (perpendicular to the slope)
  fit      int    0 keep position, 1 centre on the terrain,
                  2 stretch to the terrain
  blend    float  transition at the edge of the form (default 0)
  refine   float  mesh edge length where the terrain changes
  inside   bool   blend inside the form (default False)
OUTPUTS
  result, draped, cut, fill, net, info
"""
