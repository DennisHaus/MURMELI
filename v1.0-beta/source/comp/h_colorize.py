"""
MURMELI 2 Tools - SWISSTOPO SWISSIMAGE
Rhino 8 Grasshopper Script component (Python 3)

Colours point clouds and meshes with the swisstopo orthophoto
SWISSIMAGE (or the national map), fetched for exactly the area
of the geometry from the federal map service (wms.geo.admin.ch).
Works for any cloud or mesh in Switzerland: LiDAR, swissALTI3D,
scans that were aligned to the terrain, or edited terrain.

INPUTS
  geo     List Access, GeometryBase   point clouds and meshes
  origin  Point3d  LV95 point at the model origin (the 'shift'
                   of an import); empty = model is in LV95
  layer   int    0 SWISSIMAGE (default), 1 national map colour,
                 2 national map grey, 3 BLW erosion risk
                 (classes), 4 BLW erosion risk (t/ha/yr)
  pixel   float  pixel size in m (default 0.25)
OUTPUTS
  result, image, info
"""
