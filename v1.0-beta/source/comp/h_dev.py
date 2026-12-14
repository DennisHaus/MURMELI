"""
MURMELI 3a Spatial Analysis - DEVIATION
Rhino 8 Grasshopper Script component (Python 3)

How far a measured terrain (scan, newer LiDAR, built state)
deviates from a reference (design, older LiDAR): every point or
vertex coloured by its distance, with statistics, a histogram
and the volumes above and below.

INPUTS
  measured   List Access, GeometryBase   cloud or mesh
  reference  List Access, GeometryBase   mesh or cloud
  mode       int    0 vertical (default), 1 shortest distance
  limit      float  colour range +/- in model units (0 = auto)
  cell       float  cell size for the volumes (0 = auto)
OUTPUTS
  result, values, mean, rms, max_abs, above, below, histogram,
  legend, info
"""
