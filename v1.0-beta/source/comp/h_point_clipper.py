"""
MURMELI 2 Tools - POINT CLOUD CLIPPER
Rhino 8 Grasshopper Script component (Python 3)

Splits a point cloud into the points inside and outside a
clipping geometry:
  closed mesh, Brep, box, SubD  -> inside / outside the
                                   volume, in 3D
  closed curves                 -> inside / outside in plan
                                   (vertical prism)
  open mesh or surface          -> below / above the surface
Colours are kept. Works on millions of points.

INPUTS
  cloud   List Access, GeometryBase   point cloud(s) or points
  clip    List Access, GeometryBase   clipping geometry
  flip    bool   swap inside and outside (default False)
OUTPUTS
  inside, outside, n_in, n_out, info
"""
