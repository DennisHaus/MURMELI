"""
MURMELI 1 Import - SWISSBUILDINGS3D DXF
Rhino 8 Grasshopper Script component (Python 3)

Imports buildings from .dxf files (swissBUILDINGS3D) as meshes.
The files are read into a hidden document, so nothing is added
to or deleted from your Rhino model.

INPUTS
  path    List Access, str   .dxf file(s)
  origin  Point3d  point moved to 0/0/0 (optional)
  join    bool   one mesh per file instead of per building
OUTPUTS
  meshes, shift, info
"""
