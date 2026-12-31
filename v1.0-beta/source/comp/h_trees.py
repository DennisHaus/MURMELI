"""
MURMELI 2 Tools - TREE FINDER
Rhino 8 Grasshopper Script component (Python 3)

Finds the single trees in a scanned cloud: place, height and
crown of each one, its own points, and a simple model of it.
Every top of the canopy is a tree, the crown reaches to the
valley between two tops. The points 'bases' go straight into
'trees' of Painted View or into Sun and Shade. Best with 5 and
more points per m2, e.g. swissSURFACE3D. Under a closed canopy
small trees stay hidden.

INPUTS
  cloud    List Access, GeometryBase   points of the vegetation
                   (or of everything)
  terrain  List Access, GeometryBase   ground: mesh, Brep or
                   cloud (empty = found in 'cloud')
  min_h    float   lowest tree in m (default 3)
  split    float   1 = default; larger = more, smaller trees,
                   smaller = fewer, larger ones (0.4 to 2.5)
  min_crown  float  smallest crown in m2 (default 2)
  cell     float   raster size (0 = auto)
  models   bool    build the simple models (default True)
OUTPUTS
  bases, tops, heights, crowns, crown_crv, coloured, models_out,
  info
"""
