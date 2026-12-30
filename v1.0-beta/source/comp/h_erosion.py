"""
MURMELI 4b Temporal Design - EROSION
Rhino 8 Grasshopper Script component (Python 3)

The terrain over time: running water cuts the ground (stream
power law, rate = k * sqrt(upstream area) * slope), so water
that gathers digs gullies. The soil settles where little water
spreads out and fills hollows and ponds; slopes creep and round
off. The result is the terrain after the given years, with
states in between and the eroded and deposited volumes. Shows
how a design would weather; a design-scale model for comparing
variants, not a forecast for one site.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  years    float  simulated years (default 100)
  k        float  how easily the ground is cut (default 0.0001)
  creep    float  soil creep in m2 per year (default 0.005)
  rain     float  rain factor, 1 = today (default 1)
  save     int    number of states in between (default 4)
  cell     float  raster size (0 = auto)
  arrows   float  spacing of the transport arrows (0 = auto,
                  -1 = off)
OUTPUTS
  result, states, years_out, change, arrows_out, film, field,
  eroded, deposited, info
"""
