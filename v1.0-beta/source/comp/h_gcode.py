"""
MURMELI 5 Export - EXPORT G-CODE
Rhino 8 Grasshopper Script component (Python 3)

Writes ready-to-print G-code for terrain tiles, without a slicer
program: perimeters along the contour of every layer, solid
bottom and top layers, sparse infill inside. Made for the tiles
of Print Tiles (positives and negatives): they have no
overhangs, so no supports are needed. Presets for Prusa MK4,
Prusa MK3S, Bambu Lab X1/P1 and Bambu Lab A1, 0.4 mm
nozzle. One .gcode file per tile, centred on the bed. A tile
that does not fit the printer is not written.

INPUTS
  tiles    List Access, GeometryBase   tile meshes in mm
  names    List Access, str   tile names, e.g. 'ids' (optional)
  printer  int    0 Prusa MK4 (default), 1 Prusa MK3S,
                  2 Bambu Lab X1/P1, 3 Bambu Lab A1
  material int    0 PLA (default), 1 PETG
  layer    float  layer height in mm (default 0.2)
  walls    int    lines around every layer (default 2)
  infill   float  sparse infill in % (default 15)
  brim     float  width of a brim in mm against lifting corners
                  (default 0 = one loop around the tile)
  temp     float  nozzle temperature (0 = by material)
  bed      float  bed temperature (0 = by material)
  folder   str    target folder
  prefix   str    file name prefix (default 'tile')
  export   bool   Button: write the files
  show     int    layer to preview (default -1 = none)
  start    str    own start G-code (optional, replaces preset)
  end      str    own end G-code (optional)
OUTPUTS
  files, preview, minutes, grams, info
"""
