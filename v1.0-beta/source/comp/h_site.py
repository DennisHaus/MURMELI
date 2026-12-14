"""
MURMELI 1 Import - SITE PLAN
Rhino 8 Grasshopper Script component (Python 3)

Layers for a site plan (Situationsplan) from vector maps:
the swisstopo base map (swissTLM3D, buildings of the official
survey) or OpenStreetMap. Buildings, roads, paths, rail, water
and streams, forest, shrubs, meadow, field, gardens, orchards,
wetland, rock, glacier and single trees come as closed
outlines in plan colours. Roads, paths, rail and streams are
drawn at their width. 'bake' writes one Rhino layer per class
with outlines and solid hatches. Works for a single house as
for a valley: the area is a curve you draw, the terrain, or a
rectangle chosen on the swisstopo map ('browse'); no terrain
is needed.

INPUTS
  terrain   List Access, GeometryBase   terrain mesh: sets the
                   area and the heights (optional)
  browse    bool   Button: choose the area on the swisstopo map
  area      List Access, GeometryBase   closed curve or
                   rectangle in the model (optional, else the
                   terrain)
  origin    Point3d  LV95 of the model origin (not needed when
                   the model is in LV95)
  source    int    0 swisstopo base map (default),
                   1 OpenStreetMap, 2 swisstopo + OSM for the
                   classes swisstopo has nothing of
  drape     bool   True = draped on the terrain, False = flat
                   at the lowest point (default)
  crown     float  crown diameter of single trees, m (default 6)
  layer     str    parent layer name (default 'Site plan')
  bake      bool   Button: bake into Rhino layers
OUTPUTS
  outlines, names, colors, centrelines, trees, area_out,
  shift, info
"""
