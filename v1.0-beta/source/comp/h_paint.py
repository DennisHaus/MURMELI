"""
MURMELI 5 Export - PAINTED VIEW
Rhino 8 Grasshopper Script component (Python 3)

An atmospheric picture of the project: bird's-eye view, first
person or the Rhino viewport, with sun, cast shadows, haze and
clouds, painted in strokes that follow the form of the ground.
The manners: soft light, after Segantini (threads of pure
colour), Kirchner (angular planes, dark contours), Turner
(watercolour, a blue and a red one), Hodler (calm planes, blue
contour), the Japanese woodblock, the pencil and the point
cloud on black or white. Several can be mixed. Flow lines and
maps of the analyses are painted in.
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
                   6 Turner red, 7 pencil, 8 points on
                   black, 9 points on white
  manner2   List Access, int   other manners to mix in
  blend     List Access, float   their shares, 0 to 1 (empty =
                   equal)
  blend_by  int    0 overlay (default), 1 distance, 2 parts,
                   3 colours only, 4 patches
  paint_map  List Access, GeometryBase   coloured mesh of an
                   analysis, painted into the ground
  map_share  float  strength of the map (default 0.75)
  map_flip  bool   light colours count as much (default False)
  map_colours  bool   the map keeps its colours (default False)
  lines     List Access, Curve   flow lines, rivers, contours
  line_width  float  width of the lines (0 = automatic)
  line_share  float  strength of the lines (0 to 3, default
                   0.75)
  line_density  float  share of the lines drawn (0 to 1,
                   default 1; the longest stay)
  draw      List Access, int   1 hachures, 2 contours, 3 slope
                   angle, 4 aspect, 5 hollows, 6 heights
  draw_share  List Access, float   their strengths (empty =
                   0.75)
  draw_step  float  height between contours or rows of
                   hachures (0 = automatic)
  slope_from  List Access, float   limits of the slope classes
                   in degrees (empty = 30, 35, 40, 45)
  sun_dir   float  sun, degrees from north (empty = manner)
  sun_alt   float  sun above the horizon (empty = manner)
  haze      float  1 = as the manner (default), 0 none, 3 thick
  relief    float  hills modelled by light (default 1, 0 to 3)
  clouds    float  0 to 1 (empty = manner)
  snow      float  snow above this height (empty = none)
  own       float  share of the terrain's own colours (0 to 1,
                   default 0.4)
  brush     float  size of the strokes (default 1)
  palette   str    path of an image whose colours are taken
  palette_share  float  how far (0 to 1, default 0.75)
  seed      int    other strokes and clouds (default 1)
  width     int    width of the picture in pixels (default 2400)
  ratio     float  width : height (default 1.6)
  folder    str    target folder (default Desktop)
  name      str    file name (default from the manner)
  show      bool   open the picture when it is done (default True)
  render    bool   Button: paint the picture
OUTPUTS
  picture, setup, info
"""
