"""
MURMELI 2 Tools - POINT Z RANGE
Rhino 8 Grasshopper Script component (Python 3)

Highest and lowest point inside closed curves (points on the
curve count too), and the height between them.

INPUTS
  pts   List Access, GeometryBase   point cloud(s) or points
  crv   List Access, Curve          closed curve(s) (optional)
OUTPUTS
  z_max, z_min, pt_max, pt_min, difference, count, info
"""
