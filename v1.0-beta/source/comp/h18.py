"""
MURMELI 3a Spatial Analysis - SECTION
Rhino 8 Grasshopper Script component (Python 3)

Cuts terrain sections along lines or any curves drawn in plan,
and draws each section flat (distance along the cut, height)
for drawings. 'cloud' is a thin slice of the terrain along the
cut, 'depth' deep, as a coloured point cloud: a sectional
model. Works on meshes, Breps and point clouds.

Several states of one site on 'terrain' (Wetness, Erosion or
Flood 'states', scans of a model over time) give one section
per state: a tree with one branch per cut and one item per
state, ready for Space-Time Stack, and a 'film' of the
profile changing, for Export Video. Coloured meshes also give
a 'band' in the terrain colours under each profile.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  crv      List Access, Curve          section line(s) in plan
  step     float  sampling distance (0 = auto)
  depth    float  depth of the thin section cloud (default
                  1 m, 0 = none)
  origin   Point3d  where the flat profiles go (optional)
  times    List Access   time or date of every state
                   (optional, several states only)
OUTPUTS
  section, profile, cloud, band, film, length, zmin, zmax, info
"""
