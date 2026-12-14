"""
MURMELI 3b Temporal Analysis - TRACES
Rhino 8 Grasshopper Script component (Python 3)

Traces with time: water particles run over the terrain and drop
a point every 'interval' minutes. Points far apart mean fast
water, dense points mean water that slows down or stays (ponds,
flats). The result is a point cloud in which every point knows
its time, coloured from ochre (start) to indigo (end), and the
paths as curves. Speed follows the slope and the water that
gathers upstream (sheet flow after Manning).

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  seeds      List Access, Point3d   start points (optional)
  n          int    automatic start points (default 400)
  minutes    float  time span in minutes (default 30)
  interval   float  minutes between two points (default 0.5)
  rain       float  rain intensity in mm/h (default 30)
  rough      float  roughness, Manning n (default 0.05 meadow)
  cell       float  raster size (0 = auto)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
  tail       float  film: tail behind each particle in
                    minutes (default 3; 0 = points pile up)
OUTPUTS
  dots, times, speeds, paths, film, legend, info
"""
