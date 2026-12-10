"""
MURMELI 3 Analysis - SECTION SERIES
Rhino 8 Grasshopper Script component (Python 3)

A series of parallel terrain sections, perpendicular to a line
(or to the start of a curve), at a set spacing. Each section
spans the whole terrain. Also drawn flat, one above the
other, and cut out as thin point clouds 'depth' deep.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  line     Curve   direction of the series (sections cut
                   perpendicular to it)
  n        int    number of sections (default 10)
  dist     float  spacing (default: line length / n)
  step     float  sampling distance (0 = auto)
  depth    float  depth of the thin section cloud (default
                  1 m, 0 = none)
  origin   Point3d  where the flat profiles go (optional)
OUTPUTS
  section, profile, cloud, cuts, length, zmin, zmax, info
"""
