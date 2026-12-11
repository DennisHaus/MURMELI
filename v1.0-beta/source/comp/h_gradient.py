"""
MURMELI 3 Analysis - GRADIENT
Rhino 8 Grasshopper Script component (Python 3)

Colours point clouds and meshes along a gradient of two or more
colours, between 'min' and 'max', like Grasshopper's Gradient.
Point clouds stay whole: no single points, millions of points
take a second or two. The value of each point is its height (or
x, y), a list of numbers ('values', e.g. of Deviation or Slope
Analysis), or the colours of a MURMELI analysis read back with
its 'legend': connect an analysis mesh and its legend to give it
other colours with the same numbers. 'new_legend' goes to the
Legend component.

INPUTS
  geometry  List Access, GeometryBase   point clouds and meshes
  values    List Access, float   one number per point or mesh
                    vertex, all objects in order (optional)
  legend    str    legend of a MURMELI analysis (optional)
  axis      int    without values or legend: 0 height (default),
                   1 x, 2 y, 3 brightness of the colours
  colors    List Access, Colour   two or more colours, from min
                   to max (default: Prussian blue, sage, paper,
                   vermilion)
  minimum   float  value of the first colour (default: smallest)
  maximum   float  value of the last colour (default: largest)
  bands     int    0 smooth (default), n = n steps
  title     str    legend title (optional)
OUTPUTS
  result, new_legend, info
"""
