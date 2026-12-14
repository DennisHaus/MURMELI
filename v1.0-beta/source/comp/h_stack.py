"""
MURMELI 3b Temporal Analysis - SPACE-TIME STACK
Rhino 8 Grasshopper Script component (Python 3)

States of a site stacked with time as height: the states of
Erosion, of Flood, or design variants. Each state becomes a
layer, flat (a space-time cube) or with its relief. Edges, one
per state (e.g. Flood 'state_edges'), are joined into a skin:
the shape of the change. A point gives the history of that
place: a line through all layers and its values.
Section curves, one per state (Section 'section' of several
states), are lined up one behind the other instead, time
running across the cut, and joined into a sheet.

INPUTS
  states  List Access, GeometryBase   meshes, Breps, clouds
                  or section curves
  times   List Access, float   time of every state (optional)
  edges   List Access, Curve   one curve per state (optional)
  height  float  stack height in model units (0 = auto)
  flat    bool   True = layers flat (default), False = relief
  point   Point3d  place for the history (optional)
OUTPUTS
  layers, frames, skin, axis, history, info
"""
