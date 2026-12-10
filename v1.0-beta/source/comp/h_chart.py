"""
MURMELI 3 Analysis - CHART
Rhino 8 Grasshopper Script component (Python 3)

Charts as geometry, to sit next to plans: bars, a line or an
area from any list of numbers, e.g. 'saturated' and 'runoff'
of Wetness over Time, Soil Water, Flood gauges, or climate data.
Daily values with dates can be summed or averaged per week,
month or year. Axes, values and labels in Helvetica, colour
fields as meshes, in the plan's colours.

INPUTS
  values   List Access, float   the numbers
  labels   List Access, str     x labels or dates (optional)
  values2  List Access, float   second series (optional)
  kind     int    0 bars (default), 1 line, 2 area
  group    int    dates: 0 none, 1 week, 2 month, 3 year
  how      int    grouping: 0 sum (rain), 1 mean (temperature)
  title    str    title (optional)
  unit     str    unit of the values (optional)
  plane    Plane  position (default World XY)
  width    float  chart width in model units (0 = auto)
  height   float  chart height (0 = width / 2.5)
  color    int    0 indigo, 1 Prussian blue, 2 ochre,
                  3 vermilion, 4 sage
OUTPUTS
  fields, lines, text, tags, labels, info
"""
