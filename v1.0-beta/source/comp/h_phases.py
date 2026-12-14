"""
MURMELI 4b Temporal Design - PHASES
Rhino 8 Grasshopper Script component (Python 3)

A design as a sequence instead of an end state: the terrain
of every phase (today, phase 1, 2, 3 ...) with the year it is
reached. Phases blends between them, so the site can be seen
at any moment ('at'), and gives the earth moved from phase to
phase. The states go to Section, Space-Time Stack or Hachures,
the film shows the work growing for Export Video.

INPUTS
  states   List Access, GeometryBase   terrain of every phase,
                    in order (first = today)
  times    List Access   year or date of every phase
                    (default 0, 1, 2 ...)
  at       List Access, float   moments to output (default:
                    the phases themselves)
  cell     float  raster size (0 = auto)
OUTPUTS
  phases, at_times, cut, fill, net, changes, film, legend, info
"""
