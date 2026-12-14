"""
MURMELI 1 Import - ORTHOPHOTO
Rhino 8 Grasshopper Script component (Python 3)

The SWISSIMAGE orthophoto (or the swisstopo map) of an area as
image files at the pixel size you choose, with world files, a
coloured preview mesh and picture frames for Rhino. Large areas
come as several sheets of at most 8000 x 8000 pixels. The
download runs in the background, Rhino stays usable. The area
is a curve you draw, 'area_out' of swisstopo Download or Site
Plan, or a rectangle chosen on the map ('browse').

INPUTS
  area     List Access, Curve   outline of the area (optional)
  browse   bool   Button: choose the area on the swisstopo map
  origin   Point3d  LV95 point at the model origin (optional)
  pixel    float  pixel size in m (default 0.5, finest 0.1)
  layer    int    0 SWISSIMAGE (default), 1 map in colour,
                  2 map in grey
  folder   str    where the images are saved (default: temp)
  run      bool   Button: download the missing sheets
  preview  bool   coloured preview mesh (default True)
  bake     bool   Button: picture frames in Rhino
OUTPUTS
  images, frames, mesh, area_out, shift, info
"""
