"""
MURMELI 2 Tools - PRINT CHECK
Rhino 8 Grasshopper Script component (Python 3)

Checks meshes before 3D printing: closed (watertight), manifold,
normals pointing outwards, degenerate faces, self-intersections,
and shows the problems as curves and points. Can repair: a quick
fix (fill holes, unify normals, remove bad faces) or a full
ShrinkWrap (Rhino 8), which wraps the geometry into one closed,
clean mesh.

INPUTS
  mesh     List Access, GeometryBase   meshes, Breps, SubDs
  repair   int    0 check only (default), 1 quick fix,
                  2 ShrinkWrap
  edge     float  ShrinkWrap edge length in model units
                  (0 = automatic, 1/200 of the size)
  offset   float  ShrinkWrap offset (default 0)
OUTPUTS
  ok, result, naked, nonmanifold, volume, info
"""
