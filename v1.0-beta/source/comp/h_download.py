"""
MURMELI 1 Import - SWISSTOPO DOWNLOAD
Rhino 8 Grasshopper Script component (Python 3)

Downloads the swisstopo tiles for an area directly from the
federal STAC API (data.geo.admin.ch): swissSURFACE3D (LiDAR,
newest tiles as .copc.laz), swissALTI3D (elevation model) or
swissBUILDINGS3D (buildings). Draw the area in your model, or
press 'browse' and draw it on the swisstopo map in your default
web browser, with the 1 km tile grid on it. The newest tile of
every 1 km square is taken, zip files are unpacked. The
download runs in the background, so Rhino stays usable.
Connect 'files' to the matching import. Nothing is shifted by
default: all stays in LV95, like the imports. 'shift' suggests
a nearby origin; connect it to 'origin' here and of the imports
to work near 0/0.

INPUTS
  area      List Access, Curve   outline(s) of the area (optional)
  browse    bool   Button: choose the area on the swisstopo map
  origin    Point3d  LV95 point at the model origin (e.g.
                     'shift'); empty = no shift
  product   int    0 swissSURFACE3D, 1 swissALTI3D 0.5 m,
                   2 swissALTI3D 2 m, 3 swissBUILDINGS3D
  folder    str    where the files are saved (default
                   Documents/MURMELI/swisstopo)
  download  bool   Button: start the download
  collection str   other STAC collection id (optional)
  ortho     bool   also save the SWISSIMAGE orthophoto of every
                   tile next to it; the imports then colour the
                   points with it, offline (default False)
  pixel     float  orthophoto pixel in m (default 0.25)
OUTPUTS
  files, tiles, area_out, shift, info
"""
