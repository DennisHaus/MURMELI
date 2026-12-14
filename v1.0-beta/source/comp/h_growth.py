"""
MURMELI 4b Temporal Design - GROWTH
Rhino 8 Grasshopper Script component (Python 3)

Planting as a design in time: trees placed today grow over the
years, slowly at first, fastest in their youth, then levelling
off (Chapman-Richards curve). For every year in 'at': crowns
in plan, simple tree volumes (for the shade and sun hours of
Slope Analysis 'obstacles', or Viewshed), heights, and how much
of an area the canopy covers. The film shows the canopy
closing over the years. Places come from Site Plan
'tree_points', Symbols 'centres' or your own points.

INPUTS
  places   List Access, Point3d   where the trees stand
  years    float  years shown in the film (default 50)
  at       List Access, float   years to output (default 0,
                  5, 10, 20, 50)
  crown    List Access, float   crown diameter of a grown tree
                  in m (one for all or one per tree; default 10)
  height   List Access, float   height of a grown tree in m
                  (default 20)
  rate     float  growth rate (default 0.06: about 25 years to
                  half size; 0.03 slow oak, 0.1 fast birch)
  age      float  age when planted in years (default 3)
  vary     float  variation between trees, 0-1 (default 0.15)
  terrain  List Access, GeometryBase   ground (optional)
  area     List Access, Curve   area for the canopy cover
                  (optional)
OUTPUTS
  crowns, trees, heights, diameters, cover, canopy, film, info
"""
