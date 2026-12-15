"""
MURMELI 3b Temporal Analysis - CURRENTS
Rhino 8 Grasshopper Script component (Python 3)

How the water moves inside a river or a flood: streamlines of
the flow worked out by Flood, evenly spaced across the whole
width of the water, thicker and darker where it runs fast.
Flow Lines follow the steepest way down and run together in
the deepest line of a channel; Currents follow the water
itself: fast in the middle, slow at the banks, bending around
islands and turning in eddies. For a river, give Flood an
'inflow' curve and a 'discharge' and connect its 'field'.

INPUTS
  field      str    'field' of Flood
  show       float  time in hours (default -1 = the moment with
                    the most water moving)
  spacing    float  distance between the lines (default:
                    about 1/8 of the river width)
  min_depth  float  shallowest water drawn, in m (default 0.03)
  arrows     float  spacing of arrows along the flow (0 = none,
                    default)
OUTPUTS
  lines, speeds, arrows_out, mesh, film, legend, info
"""
