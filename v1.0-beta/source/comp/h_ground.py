"""
MURMELI 2 Tools - GROUND FILTER
Rhino 8 Grasshopper Script component (Python 3)

Separates the ground from vegetation, buildings and other objects
in point clouds without classes (scans, drone or older data).
Simple Morphological Filter (SMRF, Pingel et al. 2013): points
far below their neighbours are noise; the lowest points per cell
are opened with growing windows, and what rises above more than
the terrain slope allows is an object; the remaining cells give a
ground surface, and every point within 'dh' of it (more on
slopes) is ground. The slope limit follows the terrain, so
hillsides and knolls stay ground. 'terrain' is the ground
surface as a mesh, also below buildings and trees. Lakes and
rivers lie as low as the ground, so points alone cannot tell
them apart: with outlines in 'water' they come out separately.

INPUTS
  cloud   List Access, GeometryBase   point cloud(s)
  cell    float  cell size in m (default 0 = auto, 4.5 x the
                 point spacing)
  window  float  largest object to remove in m, e.g. the
                 biggest building (default 40)
  slope   float  terrain slope allowed everywhere, 0.15 = 15 %
                 (default); steeper where the terrain is steeper
  dh      float  height tolerance in m (default 0.3)
  water   List Access, Curve   outlines of lakes and rivers,
                 e.g. 'lakes' and 'banks' of River Network
                 (optional)
OUTPUTS
  ground, other, noise, water_pts, terrain, classes, info
"""
