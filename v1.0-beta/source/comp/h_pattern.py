"""
MURMELI 2 Tools - PATTERN FILL
Rhino 8 Grasshopper Script component (Python 3)

Fills areas with your own pattern, e.g. the forest of Site
Plan with tree signs, a field with furrows or a meadow with
grass ticks: the pattern curves are repeated over every area
and cut at its outline (or only whole copies are kept). A
coloured mesh as 'texture', e.g. the hillshade or slope of
Slope Analysis, gives the areas as meshes in its colours, as
if the analysis were printed only inside them; an image file
is repeated over the areas like a wallpaper.

INPUTS
  regions  List Access, GeometryBase   closed curves or flat
                  surfaces (e.g. Site Plan 'forest')
  pattern  List Access, Curve   one tile of the pattern
                  (optional)
  scale    float  size of the pattern (default 1)
  angle    float  rotation in degrees (default 0)
  gap      float  extra space between the tiles (default 0)
  stagger  bool   every other row shifted by half a tile
                  (default False)
  whole    bool   keep only whole copies, no cut pieces
                  (default False)
  texture  List Access, Mesh   coloured mesh to print into the
                  areas (optional)
  image    str    image file repeated over the areas (optional)
  image_size float  width of one image copy (default: 1/10 of
                  the extent)
  cell     float  mesh size for 'texture' / 'image' (default:
                  auto)
OUTPUTS
  curves, mesh, outlines, info
"""
