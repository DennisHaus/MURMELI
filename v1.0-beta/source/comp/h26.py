"""
MURMELI 5 Export - 3D PRINT FILES (STL)
Rhino 8 Grasshopper Script component (Python 3)

Writes meshes, Breps and SubDs to an .stl file for 3D printing,
directly from Grasshopper: no dialog, nothing is added to or
selected in your Rhino model.

INPUTS
  geo     List Access, GeometryBase   geometry to export
  folder  str    target folder
  name    str    file name (default "murmeli.stl")
  export  bool   connect a Button: writes the file
  scale   float  scale factor, e.g. 0.001 for 1:1000 (default 1)
  unit    int    0 mm (default), 1 model units
  binary  bool   binary STL (default True, smaller)
OUTPUTS
  path, triangles, info
"""
