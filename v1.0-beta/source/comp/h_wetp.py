"""
MURMELI 3b Temporal Analysis - WETNESS OVER TIME
Rhino 8 Grasshopper Script component (Python 3)

How wet the ground is over a real period of rain: daily
precipitation from a MeteoSwiss station (downloaded), from a
CSV file (e.g. exported from the Klimakalender) or from a list
is run through a soil water balance (TOPMODEL, daily: rain,
evaporation, drainage). Every day the wettest places, after the
wetness index of the terrain, fill up first. The result is the
share of days each place was saturated, and the saturated area
and runoff day by day. A second terrain in 'compare' (e.g. the
design) runs through the same days: the difference shows where
the project makes the ground wetter or drier. 'states' are
one mesh per week, month or year, and 'film' gives the daily
wetness to Export Video.

INPUTS
  terrain    List Access, GeometryBase   mesh, Brep or cloud
  compare    List Access, GeometryBase   second terrain
                    (optional, e.g. the design)
  station    str    MeteoSwiss station, e.g. SMA (Zuerich),
                    BER, THU (Thusis), DAV ... (optional)
  start      str    first day, YYYY-MM-DD (default: a year ago)
  end        str    last day (default: the latest data)
  table      str    path of a CSV with date and precipitation
                    (optional, instead of 'station')
  rain       List Access, float   daily rain in mm (optional)
  pet        float  potential evaporation, mm/day in summer
                    (default 3.5; winter ~0.3)
  storage    float  soil water the ground can hold, mm (def. 120)
  decay      float  TOPMODEL m: how fast drainage falls, mm (25)
  cell       float  raster size (0 = auto)
  min_depth  float  depth of a pond (default: auto,
                    4 x terrain roughness, min. 1 cm)
OUTPUTS
  mesh, difference, states, state_dates, states_compare, film,
  film_compare, days, saturated, runoff, dates, legend, info
"""
