"""
MURMELI 4a Spatial Design - RELATIVE AREA
Rhino 8 Grasshopper Script component (Python 3)

Raises or lowers the terrain inside closed curves, relative to
the existing terrain (Docofossor 'form'). By default the curve
is the outline of the raised or lowered area and the slope lies
outside. With inside = True the slope lies inside and meets the
terrain exactly at the curve. Works directly on point clouds
and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  crv      List Access, Curve          closed boundary curve(s)
  h        float  height, + = raise, - = lower (default -1 m)
  sa       float  max. slope angle in degrees (default 33)
  inside   bool   slope inside the curve (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
  level    bool   False = add h (parallel to the slope),
                  True = cut and fill to the height h, level
                  (default False)
OUTPUTS
  result, cut, fill, net, info
"""
