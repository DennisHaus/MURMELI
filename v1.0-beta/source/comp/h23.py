"""
MURMELI 3 Analysis - WATERSHED
Rhino 8 Grasshopper Script component (Python 3)

Catchment areas (watersheds): which part of the terrain drains
into which depression or off the site, with outlines and areas.
With outlet points, the upstream catchment of every point
instead, with its runoff for a rain event. 'select' picks single
catchments by a point inside or by number: their outline, mesh
and area come out separately, the others turn grey.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  pts        List Access, Point3d   outlet points (optional)
  min_area   float  smallest catchment shown, m2 (0 = 1 %)
  rain       float  rain in mm for 'runoff' (default 10)
  coeff      float  runoff coefficient 0-1 (default 1)
  snap       float  snap radius for outlet points (default
                    2 cells)
  cell       float  raster size (0 = auto)
  min_depth  float  min. depth of a depression (default 1 cm)
  select     List Access   catchments to pick: points (click
                    into a catchment) or numbers (0 = largest)
OUTPUTS
  outline, area, runoff, outlet, mesh, picked, picked_mesh,
  picked_area, info
"""
