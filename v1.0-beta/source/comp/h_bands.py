"""
MURMELI 3b Temporal Analysis - BANDS
Rhino 8 Grasshopper Script component (Python 3)

Many runs instead of one line: the rain is simulated again and
again, from a light shower to a heavy storm, on dry and on wet
ground. Counting how often each place is under water turns the
many shorelines into a band, from 'always wet' (indigo) to 'wet
only once' (pale). Its two edges are the envelope: 'ever wet'
and 'always wet'. A shoreline becomes a zone.
  model 0  ponds: depressions filled with the runoff (fast,
           as Water Accumulation)
  model 1  flood: shallow water flowing over the terrain (as
           Flood; about a minute per run)

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  model      int    0 ponds (default), 1 flood
  runs       int    number of runs (default 12, flood 6)
  rain_min   float  lightest rain in mm (default 10)
  rain_max   float  heaviest rain in mm (default 120)
  wet_min    float  share of the rain that runs off on dry
                    ground (default 0.3)
  wet_max    float  same on wet ground (default 1.0)
  depth      float  water from this depth counts, in m
                    (default 0.02)
  cell       float  raster size (0 = auto)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
OUTPUTS
  mesh, ever, always, bands, share, legend, info
"""
