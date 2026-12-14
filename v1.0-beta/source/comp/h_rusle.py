"""
MURMELI 3a Spatial Analysis - EROSION RISK
Rhino 8 Grasshopper Script component (Python 3)

Potential soil loss by water in t per ha and year, with the
revised universal soil loss equation (RUSLE): A = R K LS C P.
LS (slope length and steepness) comes from the terrain and the
multiple flow directions, R (rain) and K (soil) from the inputs.
C (cover) comes from the scan when 'surface' is connected: a
swissSURFACE3D import with all classes and SWISSIMAGE colours.
Trees and shrubs are found by their height above the ground,
buildings and water by their class, meadow, open field and
roads by their colour; with 'origin' the roads of swissTLM3D
are added. Buildings and roads hold no soil, and their water
is drained. Zones override the scan. For comparing designs
and covers; the federal erosion risk map (BLW) can be laid
over the terrain with swisstopo SWISSIMAGE, layer 3.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  surface    List Access, GeometryBase   classified scan
  classes    List Access, int   LAS class of every point
  origin     Point3d  LV95 of the model origin: adds the
                      swissTLM3D roads (optional, online)
  r          float  rain erosivity (default 1150)
  k          float  soil erodibility (default 0.033)
  c          float  C of open fields (default 0.1, arable)
  zones      List Access, Curve   areas with another cover
  zone_c     List Access, float  C for every zone
  p          float  support practice factor (default 1)
  limit      float  outline from this loss, t/ha/yr (default 4)
  lmax       float  longest slope length in m (default 300)
  cell       float  raster size (0 = auto)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
  arrows     float  spacing of downhill arrows (0 = none)
OUTPUTS
  mesh, cover, risk_zones, arrows_out, field, loss, mean,
  legend, info
"""
