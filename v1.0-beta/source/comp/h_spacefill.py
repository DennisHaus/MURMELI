"""
MURMELI 4b Temporal Design - SPACE TO BE FILLED
Rhino 8 Grasshopper Script component (Python 3)

Designs a space that events fill over time: a retention basin
that water fills, a hollow behind a dam that debris flows or
sediment fill, event by event. Material enters at 'source' and
spreads as a surface that falls away from the source with
'slope' (0 = level, as water; a few % for sediment, more for
debris). Gives the terrain after every event, how full the
space is, and the event at which it overflows: the capacity of
the design. Shape the space with the design tools, check it
here, and let the events finish the form.

INPUTS
  terrain  List Access, GeometryBase   the designed terrain
  source   Point3d  where the material or water enters
  volume   List Access, float   m3 per event (one value for
                    every event, or one per event)
  events   int    number of events when 'volume' is one value
                  (default 5)
  slope    float  fall of the filling surface away from the
                  source in % (default 0 = level, water)
  area     List Access, Curve   the space to be filled (closed
                  curves, optional)
  cell     float  raster size (0 = auto)
OUTPUTS
  result, states, outlines, levels, filled, capacity, full,
  film, field, cut, fill, net, legend, info
"""
