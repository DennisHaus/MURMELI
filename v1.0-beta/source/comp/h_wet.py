"""
MURMELI 3a Spatial Analysis - WETNESS INDEX
Rhino 8 Grasshopper Script component (Python 3)

Where the ground tends to be wet or saturated: the topographic
wetness index ln(a / tan b) combines the area that drains to a
place (a, from multiple flow directions) with its slope (b).
High values: valley floors, hollows, foot of slopes, flat ground
below large slopes. A static map, quick and robust; the input
for Wetness Event and Wetness over Time.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  wet        float  index from which the ground counts as wet
                    (default 0 = the wettest 20 %)
  cell       float  raster size (0 = auto)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
OUTPUTS
  mesh, wet_zones, share, legend, info
"""
