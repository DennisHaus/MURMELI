"""
MURMELI 5 Export - EXPORT PDF
Rhino 8 Grasshopper Script component (Python 3)

A plan as a PDF, seen from above, at a true scale. Set a paper
size, a scale, or an area drawn in the model; whatever is
missing is worked out (the scale rounds to a standard one).
Meshes and point clouds are rendered from the top with their
colours and a soft hillshade, curves stay vectors on top. With
'render' off the meshes become contour lines instead. A short
title line with scale bar and north arrow sits below. The file
name holds the content and the scale, e.g.
'terrain_render_1-500_A3.pdf'.

INPUTS
  geo     List Access, GeometryBase   meshes, clouds, curves,
                                      Breps, points
  name    str    content, for the title and the file name
  area    Curve  area of the plan in the model (optional)
  scale   float  scale denominator, 500 = 1:500 (0 = fit)
  paper   str    A4, A3 (default), A2, A1, A0 or auto
  render  bool   True: rendered top view (default),
                 False: lines only (contours)
  step    float  contour interval (0 = auto with lines,
                 none with render)
  dpi     int    resolution of the rendered view (default 300)
  folder  str    target folder
  export  bool   Button: write the PDF
OUTPUTS
  file, frame, info
"""
