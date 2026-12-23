"""
MURMELI 1 Import - RIVER NETWORK
Rhino 8 Grasshopper Script component (Python 3)

The river system of swisstopo (swissTLM3D) as a connected
network: every reach from one confluence to the next is one
curve, drawn in the direction the water flows, with its name,
kind (river, stream, canal, culvert) and stream order after
Strahler (1 = spring stream, higher = larger river). Also
springs, confluences, lakes, the banks of wide rivers, and
lines across every river that enters the area, ready for
'inflow' of Flood, with the mean flow of each from the FOEN.
Connect 'rivers' to Flow Lines or Watershed and the water
follows them through culverts. Site Plan draws the same
rivers as bands for a plan; this component gives the system
behind them.

Without 'file' the network comes from the swisstopo vector
tiles, for any area up to 20 x 20 km. For the original data
with exact heights, download swissTLM3D as GeoPackage from
swisstopo, unzip it and connect the .gpkg to 'file'.

INPUTS
  browse     bool   Button: choose the area on the swisstopo map
  area       List Access, GeometryBase   closed curve in the
                    model, e.g. 'area_out' (optional)
  terrain    List Access, GeometryBase   sets the area and lays
                    the rivers on the ground (optional)
  origin     Point3d  LV95 of the model origin (empty = none)
  file       str    swissTLM3D GeoPackage (.gpkg, optional)
  min_order  int    smallest stream order shown (default 1)
  culverts   bool   show underground reaches (default True)
  month      int    month of 'discharge', 1-12 (0 = year)
OUTPUTS
  rivers, names, orders, kinds, lengths, sources, confluences,
  inflow, discharge, outflow, lakes, banks, area_out, shift,
  info
"""
