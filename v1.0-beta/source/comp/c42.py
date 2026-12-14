"""
MURMELI 4a Spatial Design - RELATIVE PATH
Rhino 8 Grasshopper Script component (Python 3)

Ridge or trench along curves, relative to the existing terrain
(Docofossor 'form'): the height h is added along the curve over
the width w and fades out with the given slope angle. Works
directly on point clouds and meshes.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  crv      List Access, Curve          path curve(s)
  h        float  height, + = ridge, - = trench (default -1 m)
  w        float  width of the full height (default 0)
  sa       float  max. slope angle in degrees (default 33)
  inside   bool   slope inside w instead of outside (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
  level    bool   False = add h (parallel to the slope),
                  True = cut and fill to the height h, level
                  (default False)
OUTPUTS
  result, cut, fill, net, info
"""
