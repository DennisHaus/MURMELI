"""
MURMELI 4a Spatial Design - RELATIVE POINT
Rhino 8 Grasshopper Script component (Python 3)

Hill or hollow at one or more points, relative to the existing
terrain (Docofossor 'form'): the height h is added at the point
and fades out smoothly with the given slope angle. Works directly
on point clouds and meshes; coarse meshes are refined where the
form lies.

INPUTS
  terrain  List Access, GeometryBase   point cloud or mesh
  pt       List Access, Point3d        centre point(s)
  h        float  height, + = hill, - = hollow (default -1 m)
  r        float  radius of the full height (default 0)
  sa       float  max. slope angle in degrees (default 33)
  inside   bool   slope inside r instead of outside (default False)
  refine   float  mesh edge length (0 = auto, -1 = off)
  level    bool   False = add h (parallel to the slope),
                  True = cut and fill to the height h, level
                  (default False)
OUTPUTS
  result, cut, fill, net, info
"""
