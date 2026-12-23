"""
MURMELI 3a Spatial Analysis - WATERSHED
Rhino 8 Grasshopper Script component (Python 3)

The catchment of a point: the whole area whose water flows
through it, with outline, area and runoff for a rain event.
Several points give nested catchments (e.g. along a river).
Without a point, the catchment of the main outlet of the site.
'select' picks single catchments: their outline, mesh and area
come out separately, the others turn grey.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  pts        List Access, Point3d   points (outlets)
  rain       float  rain in mm for 'runoff' (default 10)
  coeff      float  runoff coefficient 0-1 (default 1)
  snap       float  snap radius for the points (default
                    5 cells)
  cell       float  raster size (default: auto, about
                    500 cells on the longer side)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
  rivers     List Access, Curve   rivers the water follows
                    (optional)
  select     List Access   catchments to pick: points (click
                    into a catchment) or numbers (0 = first)
OUTPUTS
  outline, area, runoff, outlet, mesh, picked, picked_mesh,
  picked_area, info
"""
