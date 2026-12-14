"""
MURMELI 3a Spatial Analysis - TERRAIN CLASSES
Rhino 8 Grasshopper Script component (Python 3)

Slope classes with design limits (accessible paths, ramps,
mowing limit, embankments) or landform classes (ridge, slopes,
flat, valley), with areas and outlines per class.

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  mode     int    0 slope classes (default), 1 landform
  breaks   List Access, float   own slope breaks in % (optional)
  radius   float  landform: neighbourhood in model units (0 =
                  10 cells)
  cell     float  raster size (0 = auto)
OUTPUTS
  mesh, names, areas, outlines, legend, colors, info
"""
