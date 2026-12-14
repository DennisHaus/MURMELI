"""
MURMELI 3b Temporal Analysis - DISPLACEMENT
Rhino 8 Grasshopper Script component (Python 3)

How the ground moved between two scans of the same site: for a
grid of places, the shape of the terrain around each place in
the first scan is searched in the second (feature tracking on
the relief, as for landslides and rock glaciers). Every place
gets a 3D vector: where that ground went and how far. Unlike
Deviation, which only measures up or down, this shows sliding.

INPUTS
  before   List Access, GeometryBase   first scan: cloud or mesh
  after    List Access, GeometryBase   second scan
  spacing  float  distance between vectors (0 = auto, ~25 across)
  window   float  size of the compared patch (0 = 2 x spacing)
  search   float  largest movement looked for (0 = window / 2)
  scale    float  arrow length factor (default 1 = true length)
  quality  float  minimum match 0-1 (default 0.6)
  cell     float  raster size (0 = auto)
OUTPUTS
  vectors, points, moves, lengths, mesh, legend, info
"""
