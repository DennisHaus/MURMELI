"""
MURMELI 3a Spatial Analysis - SLOPE ANALYSIS
Rhino 8 Grasshopper Script component (Python 3)

Colours the terrain by slope, aspect, elevation, hillshade, sun
hours or irradiation, or as relief shading (multidirectional,
Swiss after Imhof, sky view), in colours after Hokusai's prints:
Prussian blue, indigo, paper, sage, ochre and vermilion.
Downhill arrows (longer where steeper), contour lines, and
sunshine duration with terrain and obstacle shadows for a
chosen place.

Accepts meshes, Breps, surfaces, SubDs, blocks, GUIDs and
Grasshopper geometry. Works on a raster sampled from the terrain.

-----------------------------------------------------------------
SETUP (zoom in on the component to add/rename inputs/outputs)

INPUTS
  terrain    List Access, GeometryBase  mesh, Brep or cloud
  obstacles  List Access, Type Hint GeometryBase  (optional)
  cell       float  raster size in model units (0 = auto)
  mode       int    display: 0 elevation, 1 slope (default),
                    2 aspect, 3 hillshade, 4 sun hours,
                    5 irradiation, 6 multidirectional
                    hillshade, 7 Swiss relief, 8 sky view
  north      float  angle of north, ccw from +Y (default 0)
  sun        bool   compute sun analysis (default False)
  place      str    city for the sun (default Zuerich), or
                    "lat, lon" in degrees
  date_from  str    "MM-DD" or "DD.MM" (default "06-21")
  date_to    str    same format (default = date_from)
  step       int    time step in minutes (default 30)
  contour    float  contour interval in model units (0 = off)
  arrows     float  spacing of downhill arrows (0 = auto,
                    -1 = off)

OUTPUTS
  mesh, values, points, slope, slope_pct, aspect, sun_hours,
  irradiation, sun_vecs, contours, arrow_crv, legend, info
-----------------------------------------------------------------
"""
