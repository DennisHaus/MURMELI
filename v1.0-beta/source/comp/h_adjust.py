"""
MURMELI 4b Temporal Design - ADJUST
Rhino 8 Grasshopper Script component (Python 3)

A feedback loop between design and process: the terrain is
tested, changed where it fails, and tested again, round after
round, until it meets a target. The process shapes the design
instead of only checking it.
  mode 0  ponds: no standing water deeper than 'target' m
          (low spots are raised step by step)
  mode 1  flood: after a rain ('rain', 'hours'), nowhere
          deeper than 'target' m (each round runs Flood)
  mode 2  slopes: no slope steeper than 'target' degrees
          (earth slides from the top to the foot, the volume
          stays the same)
Changes only inside 'area'. 'states' and 'history' show every
round; the film shows the terrain settling.

INPUTS
  terrain     List Access, GeometryBase   point cloud or mesh
  area        List Access, Curve   where changes are allowed
  mode        int    0 ponds (default), 1 flood, 2 slopes
  target      float  depth in m (modes 0, 1; default 0.1) or
                     slope in degrees (mode 2; default 30)
  rain        float  rain in mm for mode 1 (default 50)
  hours       float  duration of the rain for mode 1 (default 1)
  iterations  int    rounds (default 6)
  cell        float  raster size (0 = auto)
  refine      float  mesh edge length (0 = auto, -1 = off)
OUTPUTS
  result, states, history, film, cut, fill, net, info
"""
