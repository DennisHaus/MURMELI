"""
MURMELI 1 Import - LAS / LAZ / COPC
Rhino 8 Grasshopper Script component (Python 3)

Reads LiDAR point clouds: .las, the compressed .laz and the
cloud-optimised .copc.laz of the newest swissSURFACE3D tiles,
with colours and classes. COPC files are read level by level,
so a small share loads fast without unpacking the whole file.
Several tiles can be read at once; they share one origin so they
line up. Optionally coloured with the SWISSIMAGE orthophoto.
The points keep their file coordinates (e.g. LV95); 'shift'
suggests a nearby origin, and connecting a point to 'origin'
moves the cloud there.
With 'split' every file becomes a cloud of its own (e.g. one
per survey date, for the Space-Time Stack); 'field' reads an
extra dimension such as a date stored in the points.

INPUTS
  path    List Access, str     .las / .laz / .copc.laz file(s)
  cls     List Access, int     classes to import (optional)
  pct     float  share of points in % (default 0.1)
  origin  Point3d  point moved to 0/0/0 (optional; without
                   it the cloud stays in file coordinates)
  ortho   bool   colour with the orthophoto (default False)
  pixel   float  orthophoto pixel size in m (default 0.25)
  split   bool   one cloud per file (default False)
  field   str    LAS dimension to read, e.g. date (optional)
OUTPUTS
  cloud, classes, shift, values, times, info
"""
