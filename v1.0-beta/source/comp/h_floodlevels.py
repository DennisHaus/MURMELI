"""
MURMELI 4b Temporal Design - FLOOD LEVELS
Rhino 8 Grasshopper Script component (Python 3)

Terraces for floods that come back at different intervals:
every terrace lies at a water level, so each one is flooded by
its own return period: the lowest every year, the next every
30 years, the highest only every 100 or 300 years. The land
is shaped for the frequency of water, not for one event. Give
the water levels (from Flood or Bands runs, or from official
flood levels) and their periods; inside 'area' the terrain is
cut and filled into flat terraces with sloped risers between
them. 'shorelines' are the water lines of every level.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  area     List Access, Curve   where the terraces go (closed)
  levels   List Access, float   water levels, absolute heights
                  in model units (optional)
  periods  List Access   return period of every level, e.g.
                  1, 30, 100 (labels; optional)
  step     float  height between terraces in m when no 'levels'
                  are given (default 0.5)
  sa       float  slope of the risers in degrees (default 26)
  refine   float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, shorelines, areas, labels, cut, fill, net, info
"""
