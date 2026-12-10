"""
MURMELI 3 Analysis - HACHURES
Rhino 8 Grasshopper Script component (Python 3)

Hachures (Schraffen) after Lehmann, Imhof and the flowline
method of Samsonov (2014): curved strokes that follow the
steepest descent, in rows between contour levels, evenly
spaced. Where the strokes spread apart on concave slopes new
ones are inserted, where they run together they stop, and
hilltops get strokes traced uphill. The terrain is smoothed
first, as hachures need simplified forms. Hachure spacing and
row height follow the map scale (Imhof: strokes at least about
half a millimetre long).
  style 0  slope: the steeper, the darker (Lehmann)
  style 1  shadow: darker away from the light (north-west)
  style 2  slope and aspect: width by slope, colour by the
           direction the slope faces

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  scale      float  map scale 1:x for the spacing (0 = auto)
  spacing    float  distance between strokes (0 = from scale)
  step       float  height between the rows (0 = from scale)
  min_slope  float  no strokes below this slope in deg (def. 2)
  smooth     int    smoothing passes of the terrain (default 2)
  style      int    0 slope (default), 1 shadow, 2 slope+aspect
  heads      bool   round heads at the top (default True)
  cell       float  raster size (0 = auto)
  states     List Access, GeometryBase   terrain over time
                    (optional, for the film)
  times      List Access, float   time of every state
OUTPUTS
  strokes, wedges, weights, rows, film, info
"""
