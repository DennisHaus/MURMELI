"""
MURMELI 2 Tools - SCAN ALIGNMENT
Rhino 8 Grasshopper Script component (Python 3)

Brings a scan of a physical model (e.g. from the Astra 2) back
onto the digital terrain, or one scan onto another (e.g. Astra 2
onto Azure Kinect): scales it, by a given factor or by the best
fit, then aligns it, with picked point pairs and/or
automatically (ICP). Afterwards scan and terrain can be compared
with Deviation, or the scan can be edited with the Design tools.
Clip away table and background first (Point Cloud Clipper).

INPUTS
  scan     List Access, GeometryBase   scanned point cloud
  target   List Access, GeometryBase   terrain: cloud or mesh
  scale    float  factor the scan is enlarged by, e.g. 500
                  for a 1:500 model, 1000 for mm to m
                  (default 0 = found by the fit)
  zex      float  vertical exaggeration of the model (default 1)
  src_pts  List Access, Point3d   points on the scan (optional)
  dst_pts  List Access, Point3d   same points on the terrain
  icp      bool   refine automatically (default True)
  max_d    float  ignore points farther than this (0 = auto)
OUTPUTS
  aligned, xform, rms, info
"""
