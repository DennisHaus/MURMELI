"""
MURMELI 4a Spatial Design - EARTHWORKS
Rhino 8 Grasshopper Script component (Python 3)

Shape a terrain, point cloud or mesh, by hand: 'start' begins in
the Rhino viewport, with a small window for the tools (raise, dig,
level, smooth), their radius, height and edge, undo and redo, and
cut and fill while you draw. Drag over the terrain, hold Shift to
smooth, press Enter when done.
The strokes are kept, not the mesh: when the terrain changes
upstream they are drawn again on the new one, they are saved with
the Grasshopper file, and 'strokes' passes them on, so a list of
them can be culled or mixed for variants.

INPUTS
  terrain   List Access, GeometryBase   cloud, mesh or Brep
  start     bool   True (Button) begins in the viewport
  tool      int    first tool: 0 raise, 1 dig, 2 level, 3 smooth
  radius    float  radius of the tool (0 = automatic)
  height    float  height of one pass (default 1 m)
  soft      float  edge of the tool, 0 steep to 1 round
                   (default 0.7)
  target    float  height for the tool level (empty = where the
                   stroke starts)
  contours  float  contour lines while you work (0 = none)
  strokes   List Access, str   strokes of another Earthworks, drawn
                   first
  refine    float  mesh edge length under the tool, clouds:
                   cell of the surface (0 = automatic, -1 =
                   off)
  objects   int    clouds, trees and houses: 0 none, 1 move with
                   the ground (default), 2 stay, 3 removed
                   where you dig or fill
  reset     bool   True (Button) removes the strokes made here
OUTPUTS
  result, cut, fill, net, strokes_out, info
"""
