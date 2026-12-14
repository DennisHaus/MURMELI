"""
MURMELI 3a Spatial Analysis - WATER ACCUMULATION
Rhino 8 Grasshopper Script component (Python 3)

Where rain water collects: every depression of the terrain is
filled with the water that runs into it during a rain event.
Full depressions overflow into the next one downhill. Returns
the water surfaces with smooth shorelines, their volumes and
water levels, and the terrain coloured by water depth.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  rain       float  rain in mm (default 50; 1 mm = 1 l/m2)
  coeff      float  runoff coefficient 0-1 (default 1)
  cell       float  raster size (0 = auto)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
OUTPUTS
  water, outline, volume, capacity, level, full, total,
  leaving, mesh, legend, info
"""
