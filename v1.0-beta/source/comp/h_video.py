"""
MURMELI 5 Export - EXPORT VIDEO
Rhino 8 Grasshopper Script component (Python 3)

Renders the 'film' outputs of MURMELI components as a video
from one fixed camera: from the top (true scale, like Export
PDF) or in perspective (a Named View, the Perspective viewport,
or a default view from the south-west). Films are layered in
the order connected, over the terrain in paper and hillshade.
Each film is stretched over the length of the video; title,
time and scale bar are written in a corner. Writes an MP4
(H.264) and, if wanted, every frame as PNG. 'frame' renders a
single still to check the picture first.

INPUTS
  films    List Access, str   'film' outputs (layers in order)
  terrain  List Access, GeometryBase   ground (optional for top)
  area     Curve  area of the video (optional)
  view     int    0 top (default), 1 perspective
  camera   str    perspective: Named View (empty = Perspective
                  viewport, else a view from the south-west)
  base     int    ground: 0 paper and hillshade (default),
                  1 terrain colours, 2 white
  seconds  float  length in seconds (default 10)
  fps      int    frames per second (default 25)
  width    int    width in pixels (default 1920)
  title    str    title in the corner (optional)
  stamp    bool   title, time and scale bar (default True)
  frame    float  still at this point of the video, 0-1
                  (default 0.5), written as PNG
  png      bool   also save every frame as PNG (default False)
  folder   str    target folder (default Desktop)
  name     str    file name (default from the films)
  export   bool   Button: render the video
OUTPUTS
  file, preview, frames, info
"""
