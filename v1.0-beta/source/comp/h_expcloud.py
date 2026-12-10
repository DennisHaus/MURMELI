# r: laspy
# r: lazrs
"""
MURMELI 5 Export - EXPORT CLOUD
Rhino 8 Grasshopper Script component (Python 3)

Writes a point cloud to a file: .las / .laz (with colours and
classes), .xyz (text), .ply or .copc.laz (cloud optimised, an
octree that web viewers stream level by level). The import
'shift' can be added back so the file is in LV95 again, e.g.
for the Swiss LiDAR Viewer, Potree or QGIS.

INPUTS
  cloud    List Access, GeometryBase   point cloud(s)
  classes  List Access, int   LAS class per point (optional)
  origin   Point3d  add this back (the import 'shift'), optional
  fmt      int    0 .las, 1 .laz (default), 2 .xyz, 3 .ply,
                  4 .copc.laz
  folder   str    target folder
  name     str    file name without extension (default "cloud")
  export   bool   Button: write the file
OUTPUTS
  path, count, info
"""
