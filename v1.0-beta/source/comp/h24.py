"""
MURMELI 3a Spatial Analysis - VOLUME CUT & FILL
Rhino 8 Grasshopper Script component (Python 3)

Compares an existing and a new terrain: cut and fill volumes
and areas, the balance, a coloured difference mesh and the
zero line where both meet.

INPUTS
  existing  List Access, GeometryBase   mesh, Brep or cloud
  design    List Access, GeometryBase   mesh, Brep or cloud
  cell      float  raster size (0 = auto)
OUTPUTS
  cut, fill, net, cut_area, fill_area, mesh, zero, legend, info
"""
