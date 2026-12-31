"""
MURMELI 1 Import - TIME TRAVEL
Rhino 8 Grasshopper Script component (Python 3)

The same place in other years: the historical national maps of
swisstopo (from 1844) or the aerial photographs of SWISSIMAGE
(from 1926), one image with world file per year, laid over the
terrain. A slider on 'year' fades from one to the next; 'film'
goes to Export Video. The download runs in the background.

INPUTS
  area     List Access, Curve   outline of the area (optional)
  browse   bool   Button: choose the area on the swisstopo map
  origin   Point3d  LV95 point at the model origin (optional)
  terrain  List Access, GeometryBase   the images are laid over
                  it (optional, else flat)
  source   int    0 historical maps (default), 1 aerial photos
  years    List Access, int   the years (empty = six of them)
  year     float  the year that 'mesh' shows (0 = the first)
  pixel    float  pixel size in m (0 = automatic)
  folder   str    where the images are saved (default: temp)
  run      bool   Button: download the missing images
  bake     bool   Button: picture frames in Rhino, one layer
                  per year
OUTPUTS
  images, years_out, mesh, states, frame, film, area_out,
  shift, info
"""
