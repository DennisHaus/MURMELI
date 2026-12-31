"""
MURMELI 1 Import - ORTHOPHOTO
Rhino 8 Grasshopper Script component (Python 3)

The SWISSIMAGE aerial photo or the swisstopo map of an area as
image files with world files, a coloured mesh (laid over the
terrain) and picture frames for Rhino. With 'years' the same
place in other years: historical maps from 1844, aerial photos
from 1926; a slider on 'year' fades from one to the next, 'film'
goes to Export Video. Large areas of today come as several
sheets. The download runs in the background. The area is a curve
you draw, 'area_out' of swisstopo Download or Site Plan, or a
rectangle chosen on the map ('browse').

INPUTS
  area     List Access, Curve   outline of the area (optional)
  browse   bool   Button: choose the area on the swisstopo map
  origin   Point3d  LV95 point at the model origin (optional)
  layer    int    0 SWISSIMAGE (default), 1 map in colour,
                  2 map in grey
  years    List Access, int   empty = today (default), or the
                  years; 0 = six over the whole time
  year     float  the year that 'mesh' shows (0 = the first)
  terrain  List Access, GeometryBase   the image is laid over
                  it (optional, else flat)
  pixel    float  pixel size in m (empty = 0.5, for other years
                  automatic)
  folder   str    where the images are saved (default: temp)
  run      bool   Button: download the missing images
  preview  bool   coloured mesh of today (default True)
  bake     bool   Button: picture frames in Rhino
OUTPUTS
  images, years_out, frames, mesh, states, film, area_out,
  shift, info
"""
