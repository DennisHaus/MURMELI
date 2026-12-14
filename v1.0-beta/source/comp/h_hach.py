"""
MURMELI 3a Spatial Analysis - HACHURES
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
With a 'field' of Erosion Risk the strokes are heavier where
more soil is lost; with Erosion, strokes mark where soil is
carried away and dots where it is laid down. heads = 2 adds
arrows at the foot of every stroke.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  scale      float  map scale, e.g. 20000 for 1:20'000
                    (default: terrain about 25 cm on paper)
  spacing    float  distance between strokes (default: 0.8 mm
                    on paper at 'scale')
  step       float  height between the rows (default: from
                    spacing and slopes)
  min_slope  float  no strokes below this slope in deg
                    (default 2)
  smooth     int    smoothing passes of the terrain (default 2)
  style      int    0 slope (default), 1 shadow, 2 slope+aspect
  heads      int    0 none, 1 round heads at the top
                    (default), 2 arrows at the foot
  cell       float  raster size (default: auto, about
                    500 cells on the longer side)
  states     List Access, GeometryBase   terrain over time
                    (optional, for the film)
  times      List Access, float   time of every state
  field      str    'field' of Erosion Risk or Erosion
                    (optional): stroke weight, stipple
OUTPUTS
  strokes, wedges, dots, weights, rows, film, info
"""
