"""
MURMELI 5 Export - PAINTED VIEW
Rhino 8 Grasshopper Script component (Python 3)

An atmospheric picture of the project: bird's-eye view, first
person or the Rhino viewport, with sun, cast shadows, haze and
clouds, painted in strokes that follow the form of the ground.
The manners: soft light, after Segantini (threads of pure
colour), Kirchner (angular planes, dark contours), Turner
(watercolour, a blue and a red one), Hodler (calm planes, blue
contour) and the Japanese woodblock. Two of them can be mixed.
Each has its own sun and sky, all of it can be changed. Writes
a PNG.

INPUTS
  terrain   List Access, GeometryBase   mesh, Brep or cloud
  trees     List Access, GeometryBase   clouds, meshes, or points
                    (one tree each)
  houses    List Access, GeometryBase   meshes, Breps or clouds
  water     List Access, GeometryBase   meshes, or closed curves
  around    List Access, GeometryBase   coarse terrain of the
                    surroundings, for the mountains behind
  view      int    0 Rhino viewport (default), 1 bird's-eye,
                   2 first person
  camera    str    view 0: Named View (empty = viewport)
  eye       Point3d   where you stand (view 1, 2)
  look      Point3d   where you look (view 1, 2)
  lens      float  lens in mm (0 = 35, first person 24)
  manner    int    0 light, 1 Segantini (default), 2 Kirchner,
                   3 Turner blue, 4 Hodler, 5 woodblock,
                   6 Turner red
  manner2   int    second manner to mix in (empty = none)
  blend     float  share of the second, 0 to 1 (default 0.5)
  blend_by  int    0 patches (default), 1 distance, 2 sky,
                   3 colours only
  sun_dir   float  sun, degrees from north (empty = manner)
  sun_alt   float  sun above the horizon (empty = manner)
  haze      float  1 = as the manner (default), 0 none, 3 thick
  clouds    float  0 to 1 (empty = manner)
  snow      float  snow above this height (empty = none)
  own       float  share of the terrain's own colours (0 to 1,
                   default 0.4)
  brush     float  size of the strokes (default 1)
  seed      int    other strokes and clouds (default 1)
  width     int    width of the picture in pixels (default 2400)
  ratio     float  width : height (default 1.6)
  folder    str    target folder (default Desktop)
  name      str    file name (default from the manner)
  show      bool   open the picture when it is done (default True)
  render    bool   Button: paint the picture
OUTPUTS
  picture, info
"""
