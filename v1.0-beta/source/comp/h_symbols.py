"""
MURMELI 1 Import - SYMBOLS
Rhino 8 Grasshopper Script component (Python 3)

Replaces repeated signs by your own symbol: every tree circle
of Site Plan, every point or small outline gets a copy of the
symbol, moved to its centre and sized to it. Optional turning
(fixed or random) and a random size spread make it look drawn
by hand.

INPUTS
  places   List Access, GeometryBase   points, circles or small
                  closed curves (e.g. Site Plan 'trees')
  symbol   List Access, GeometryBase   the symbol (curves,
                  hatches, meshes, surfaces)
  size     float  size factor (default 1: as large as each
                  place; for points: the symbol's own size)
  angle    float  rotation in degrees (default 0)
  random   bool   random rotation (default False)
  spread   float  random size variation 0-1 (default 0)
  seed     int    random seed (default 1)
OUTPUTS
  symbols, centres, info
"""
