"""
MURMELI 3 Analysis - SECTION
Rhino 8 Grasshopper Script component (Python 3)

Cuts terrain sections along lines or any curves drawn in plan,
and draws each section flat (distance along the cut, height)
for drawings. 'cloud' is a thin slice of the terrain along the
cut, 'depth' deep, as a coloured point cloud: a sectional
model. Works on meshes, Breps and point clouds.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  crv      List Access, Curve          section line(s) in plan
  step     float  sampling distance (0 = auto)
  depth    float  depth of the thin section cloud (default
                  1 m, 0 = none)
  origin   Point3d  where the flat profiles go (optional)
OUTPUTS
  section, profile, cloud, length, zmin, zmax, info
"""
