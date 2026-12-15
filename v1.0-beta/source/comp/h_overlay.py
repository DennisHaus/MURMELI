"""
MURMELI 2 Tools - OVERLAY
Rhino 8 Grasshopper Script component (Python 3)

Lays a coloured mesh, e.g. the hillshade or slope of Slope
Analysis, as a flat, semi-transparent layer over a plan, as in
Photoshop: with an opacity and a blend mode (normal, multiply,
screen, overlay, soft light, darken, lighten). With a 'base'
(e.g. the Orthophoto or Pattern Fill mesh) the layers are mixed
exactly into one flat mesh and image. Without a base the result
is a transparent PNG for a picture frame over anything (multiply
and screen exact for grey layers such as a hillshade).

INPUTS
  layer    List Access, GeometryBase   coloured mesh(es) on top
  base     List Access, GeometryBase   coloured mesh(es) below
                  (optional)
  mode     int    0 normal, 1 multiply (default), 2 screen,
                  3 overlay, 4 soft light, 5 darken, 6 lighten
  opacity  float  0-1 (default 0.5)
  regions  List Access, Curve   closed curves: only inside
                  (optional)
  res      float  pixel size in model units (default: auto)
  z        float  height of the flat layer (default: above all)
  file     str    PNG to write (default: temp folder)
  bake     bool   Button: picture frame in Rhino
OUTPUTS
  mesh, image, frame, info
"""
