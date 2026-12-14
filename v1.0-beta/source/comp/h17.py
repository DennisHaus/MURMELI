"""
MURMELI 3a Spatial Analysis - CONTOURS
Rhino 8 Grasshopper Script component (Python 3)

Contour lines, joined into continuous curves and split into
minor and major lines. The terrain is read as a fine height
grid, so lines end cleanly at the edge of the model.
'generalize' smooths the terrain itself on a larger scale
(fewer, calmer lines), 'smooth' rounds off the small steps of
the lines, 'simplify' removes points, 'drop_small' removes
short lines and small islands.

INPUTS
  terrain     List Access, GeometryBase   mesh, Brep or cloud
  step        float  height step (default: about 20 lines)
  base        float  reference height (default 0)
  major       int    every n-th line is major (default 5)
  smooth      float  smoothing passes 0-20 (default 2)
  simplify    float  max. deviation when removing points
                     (default 0 = off)
  generalize  float  size of the forms to smooth away, in
                     model units (default 0 = off)
  drop_small  bool   remove short lines (default False)
  min_length  float  shortest line kept (default: 5 % of the
                     model width)
OUTPUTS
  minor, majors, heights, info
"""
