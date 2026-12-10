"""
MURMELI 3 Analysis - LEGEND
Rhino 8 Grasshopper Script component (Python 3)

Draws the legend of any MURMELI analysis as geometry for plans:
connect the 'legend' output of the analysis to 'legend', done.
Colour ramps become a smooth colour bar with values, classes
become colour fields with their names; title and notes in
Helvetica. Several legends sit side by side. Change the size,
the position, the title, the number of values or the class
names if needed.

INPUTS
  legend   List Access, str   'legend' output(s) of analyses
  plane    Plane   position (default World XY at the origin)
  size     float   height of one field in model units
                   (default 5 m)
  title    str     other title (optional)
  steps    int     values along a colour bar (default 5)
  names    List Access, str   other class names (optional)
OUTPUTS
  fields, text, tags, labels, info
"""
