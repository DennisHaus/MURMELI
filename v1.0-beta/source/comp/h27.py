"""
MURMELI 2 Tools - PRINT TILES
Rhino 8 Grasshopper Script component (Python 3)

The whole 3D print workflow in one component: from a point
cloud (or mesh) and an outline to closed, print-ready tiles
that fit the printer, at a chosen scale. Every tile comes as a
positive (terrain block) and as a negative (mould for sand,
plaster or concrete, printed flat side down, with a rim).
Adjacent tiles share their edges exactly. Send the tiles to
Export G-code to print them, or to Export STL.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  outline  List Access, Curve   closed outline(s) (optional)
  scale    float  scale denominator, 500 = 1:500 (default 500)
  px, py, pz  float  printer build volume in mm
                     (default 245 x 245 x 245)
  zex      float  vertical exaggeration (default 1)
  base     float  material below the lowest point / behind the
                  cavity in mm (default 10)
  rim      float  negatives: rim height in mm (default 15)
OUTPUTS
  positive, negative, preview, cuts, ids, heights, info
"""
