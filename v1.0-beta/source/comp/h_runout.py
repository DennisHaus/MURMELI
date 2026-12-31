"""
MURMELI 3b Temporal Analysis - RUN-OUT
Rhino 8 Grasshopper Script component (Python 3)

Where a debris flow or falling rocks go: from a place of
release many paths run down the terrain, spread where the land
opens, lose speed by friction and stop. Gives the paths, how
often every place is reached, the highest speed, the deposit
and a film. A debris flow follows Perla's two-parameter
friction, rockfall a sliding friction after the first impact.
A study for designing, no hazard map: that needs a specialist.
(Web Simulation, tool debris, runs a full simulation.)

INPUTS
  terrain  List Access, GeometryBase   mesh, Brep or cloud
  start    List Access, GeometryBase   where it begins: points,
                   or closed curves around the release area
  kind     int     0 debris flow (default), 1 rockfall
  volume   float   debris: volume in m3 (default 5000)
  friction  float  sliding friction (0 = default: debris 0.12,
                   rocks 0.62)
  drag     float   debris: mass to drag ratio in m (default 40)
  spread   float   0 = one line, 1 = default, 2 = wide
  paths    int     number of paths (default 800)
  houses   List Access, GeometryBase   things in the way
  forest   List Access, Curve   closed curves around forest: it
                   brakes rocks
  show     int     colours: 0 how often (default), 1 speed,
                   2 deposit
  seed     int     another chance (default 1)
  cell     float   raster size (0 = auto)
OUTPUTS
  mesh, path_crv, outline, ends, speeds, hit, film, field,
  legend, info
"""
