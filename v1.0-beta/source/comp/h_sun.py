"""
MURMELI 3b Temporal Analysis - SUN AND SHADE
Rhino 8 Grasshopper Script component (Python 3)

Sun and shade in the course of the day and of the year. The
shade comes from the terrain, from houses, from the mountains
around ('around') and from trees, which let some of the light
through. Gives the hours of sun for every day you name, the
outlines of the shadows at one time of the day, and a film of
the shade wandering over the site.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  trees    List Access, GeometryBase   clouds, meshes, or points
                   (one tree each)
  houses   List Access, GeometryBase   meshes, Breps or clouds
  around   List Access, GeometryBase   coarse terrain of the
                   surroundings, for the shade of mountains
  days     List Access, str   dates, e.g. 21.6. or 2026-12-21
                   (empty = 21.3., 21.6. and 21.12.)
  moment   str     time of day for 'shadow' (default 15:00)
  hours_from  float  first hour that counts (default 0)
  hours_to    float  last hour that counts (default 24)
  step     float   minutes between two suns (default 20)
  through  float   light that passes a crown, 0 to 1 (default
                   0.2; bare trees in winter about 0.6)
  tree_h   float   height of trees given as points, in m
                   (default 12)
  place    str     a city (Zuerich, Chur, Tokyo ...) or latitude,
                   longitude, e.g. 46.8, 9.4 (empty = from the
                   LV95 coordinates, else Zurich)
  zone     float   clock minus UTC in hours (empty = Central
                   Europe with summer time)
  north    float   direction of north in degrees, against the
                   clock from +Y (default 0)
  measure  int     0 hours of sun (default), 1 energy in kWh/m2
  cell     float   raster size (0 = auto)
OUTPUTS
  mesh, states, values, shadow, suns, film, legend, info
"""
