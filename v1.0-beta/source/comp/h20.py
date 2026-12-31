"""
MURMELI 3a Spatial Analysis - SLOPE ANALYSIS
Rhino 8 Grasshopper Script component (Python 3)

Colours the terrain by slope, aspect, elevation or hillshade, or
as relief shading (multidirectional, Swiss after Imhof, sky
view), in colours after Hokusai's prints: Prussian blue, indigo,
paper, sage, ochre and vermilion. Downhill arrows (longer where
steeper) and contour lines. The sun has a component of its own:
Sun and Shade.

Accepts meshes, Breps, surfaces, SubDs, blocks, GUIDs and
Grasshopper geometry. Works on a raster sampled from the terrain.

-----------------------------------------------------------------
SETUP (zoom in on the component to add/rename inputs/outputs)

INPUTS
  terrain    List Access, GeometryBase  mesh, Brep or cloud
  cell       float  raster size in model units (0 = auto)
  mode       int    display: 0 elevation, 1 slope (default),
                    2 aspect, 3 hillshade, 6 multidirectional
                    hillshade, 7 Swiss relief, 8 sky view
  north      float  angle of north, ccw from +Y (default 0)
  contour    float  contour interval in model units (0 = off)
  arrows     float  spacing of downhill arrows (0 = auto,
                    -1 = off)

OUTPUTS
  mesh, values, points, slope, slope_pct, aspect, contours,
  arrow_crv, legend, info
-----------------------------------------------------------------
"""
