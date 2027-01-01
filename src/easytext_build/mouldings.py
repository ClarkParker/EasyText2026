"""Named edge profiles (mouldings) as point lists in the unit square, for `.ET Profile`, `verify` and the tests.

A profile runs from (0, 1) on the wall to (1, 0) on the cap (docs/03, "Edge profiles"): x is the distance from the
inner point along the cap normal, y along the wall normal, the corner of the solid is (1, 1) and the material lies
towards (0, 0). `.ET Text UV` looks a bevel vertex up by its distance to the cap (x) first, so every moulding here is
monotone: x never decreases and y never increases along the path. That rules out a true half-round bead at the
corner; the beads stand on the chamfer as quarter arcs instead.

Mesh Bevel takes the evaluated points of the profile's first spline and resamples them to Segments + 1 points
linearly by point index, not by length (`fill_from_custom` in source/blender/geometry/intern/mesh_bevel.cc, v5.3.1).
Every moulding is therefore handed over as a polyline of SEGMENTS equal chords (resampled by length from a fine
path), so index and length agree and `.ET Text UV`, which resamples by length, sees the same points. Where a
moulding has a sharp shoulder, its pieces are commensurate: the shoulders and the arcs are whole multiples of one
unit, the shoulders lie on chord ends (SEGMENTS is a multiple of every unit count), and MOULDINGS names the
multiple, so `.ET Profile` rounds Segments up to it and a sample lands on every shoulder (as for Step and Double
Step).

This module imports no bpy, so the unit tests can check the geometry without Blender.
"""

from __future__ import annotations

import math

ARC_RESOLUTION = 64  # points per quarter arc while the path is built (fine; the handed-over polyline is resampled)
ARC_POLY = 2 * ARC_RESOLUTION * math.sin(math.pi / (4 * ARC_RESOLUTION))  # length of the polyline of a unit quarter arc
SEGMENTS = 60  # chords of every moulding handed over: a multiple of each shoulder count (2, 3, 4, 5, 6)

Point = tuple[float, float]
START: Point = (0.0, 1.0)
END: Point = (1.0, 0.0)

# every option of the Profile Type menu, in menu order (the built-in shapes, the mouldings, Custom last)
PROFILE_TYPES = (
    "Round",
    "Chamfer",
    "Flat Chamfer",
    "Faceted",
    "Cove",
    "Cavetto",
    "Scotia",
    "Fillet and Cove",
    "Double Cove",
    "Ogee",
    "Reverse Ogee",
    "Roman Ogee",
    "Bullnose",
    "Thumbnail",
    "Bead",
    "Double Bead",
    "Step",
    "Double Step",
    "Triple Step",
    "Stair Round",
    "Custom",
)
BUILT_IN = ("Round", "Chamfer", "Cove", "Ogee", "Step", "Double Step", "Custom")  # made with nodes in et_profile


def arc(centre: Point, radius: float, start_deg: float, end_deg: float, radius_y: float | None = None) -> list[Point]:
    """Points of a circular (or, with `radius_y`, elliptical) arc about `centre`, both ends included, sampled at
    ARC_RESOLUTION points per quarter turn."""
    ry = radius if radius_y is None else radius_y
    count = max(1, round(ARC_RESOLUTION * abs(end_deg - start_deg) / 90.0))
    points = []
    for i in range(count + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / count)
        points.append((centre[0] + radius * math.cos(a), centre[1] + ry * math.sin(a)))
    return points


def path(*pieces: list[Point] | tuple[Point, ...]) -> list[Point]:
    """One polyline from consecutive pieces; a point equal to the one before it (the shared end) is dropped."""
    points: list[Point] = []
    for piece in pieces:
        for p in piece:
            if not points or abs(p[0] - points[-1][0]) > 1e-9 or abs(p[1] - points[-1][1]) > 1e-9:
                points.append((float(p[0]), float(p[1])))
    return points


def stairs(steps: int) -> list[Point]:
    """Stair profile with `steps` equal steps, 2 * steps + 1 points, as `_stairs` in et_profile builds it."""
    h = 1.0 / steps
    points = [START]
    for k in range(steps):
        points.append(((k + 1) * h, 1.0 - k * h))
        points.append(((k + 1) * h, 1.0 - (k + 1) * h))
    return path(points)


def mirror(points: list[Point]) -> list[Point]:
    """The profile reflected across the diagonal from (0, 1) to (1, 0): convex becomes concave, the ends stay."""
    return [(1.0 - y, 1.0 - x) for x, y in points]


def length(points: list[Point]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:], strict=False))


def resample(points: list[Point], segments: int = SEGMENTS) -> list[Point]:
    """The polyline resampled evenly by length into `segments` chords; the ends stay exact."""
    arcs = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arcs.append(arcs[-1] + math.dist(a, b))
    total = arcs[-1]
    out: list[Point] = []
    j = 0
    for k in range(segments + 1):
        s = total * k / segments
        while j < len(points) - 2 and arcs[j + 1] < s - 1e-12:
            j += 1
        span = arcs[j + 1] - arcs[j]
        t = 0.0 if span == 0.0 else min(1.0, max(0.0, (s - arcs[j]) / span))
        out.append(
            (points[j][0] + t * (points[j + 1][0] - points[j][0]), points[j][1] + t * (points[j + 1][1] - points[j][1]))
        )
    out[0], out[-1] = points[0], points[-1]
    return out


def _solve(f, lo: float, hi: float) -> float:
    """Root of the monotone function `f` in (lo, hi) by bisection."""
    flo = f(lo)
    for _ in range(80):
        mid = (lo + hi) / 2
        fmid = f(mid)
        if (fmid < 0) == (flo < 0):
            lo, flo = mid, fmid
        else:
            hi = mid
    return (lo + hi) / 2


def _mouldings() -> dict[str, tuple[list[Point], float]]:
    s, e = START, END
    r2 = math.sqrt(2.0)
    # a shoulder q and a quarter arc of radius 1 - q that is four shoulders long: shoulder, arc, land = 1 + 4 + 1
    q = ARC_POLY / (4.0 + ARC_POLY)
    bullnose = path([s, (0.0, 1.0 - q)], arc((0.0, 0.0), 1.0 - q, 90, 0), [e])
    # quirk, convex bead, concave cove (an S of two equal arcs, smooth), land: 1 + 2 + 2 + 1
    rho = (1.0 - q) / 2.0
    roman_ogee = path(
        [s, (0.0, 1.0 - q)],
        arc((0.0, 1.0 - q - rho), rho, 90, 0),
        arc((2.0 * rho, 1.0 - q - rho), rho, 180, 270),
        [e],
    )
    ogee = path(arc((0.0, 0.5), 0.5, 90, 0), arc((1.0, 0.5), 0.5, 180, 270))  # as the node Ogee, for the mirror
    reverse_ogee = mirror(ogee)  # concave first, then convex (cyma reversa); smooth, no shoulder
    # a fillet of 0.25 into a concave quarter of 0.75 and out over a fillet of 0.25, tangent all along
    cavetto = path([s, (0.0, 0.75)], arc((0.75, 0.75), 0.75, 180, 270), [e])
    # a fillet of 0.25 into a quarter ellipse (1 deep, 0.75 high): the hollow is deeper towards the cap
    scotia = path([s, (0.0, 0.75)], arc((1.0, 0.75), 1.0, 180, 270, radius_y=0.75))
    # a cove of radius f from the wall, then a riser parallel to the wall and the cap: 4 + 1 + 1
    f = 4.0 / (4.0 + ARC_POLY)
    fillet_and_cove = path(arc((f, 1.0), f, 180, 270), [(1.0, 1.0 - f), e])
    # a 45 degree cut between two shoulders, the cut four shoulders long: 1 + 4 + 1
    c = r2 / (4.0 + r2)
    flat_chamfer = path([s, (0.0, 1.0 - c), (1.0 - c, 0.0), e])
    # three equal flats on the unit circle (a low-poly round): 1 + 1 + 1
    faceted = path([s, (0.5, math.sqrt(3.0) / 2.0), (math.sqrt(3.0) / 2.0, 0.5), e])
    # a shoulder into a quarter ellipse (1 wide, 1 - q high), four shoulders long: 1 + 4
    qt = _solve(lambda t: length(arc((0.0, 0.0), 1.0, 90, 0, radius_y=1.0 - t)) - 4.0 * t, 0.05, 0.6)
    thumbnail = path([s, (0.0, 1.0 - qt)], arc((0.0, 0.0), 1.0, 90, 0, radius_y=1.0 - qt))
    # a quarter-round bead standing on the chamfer between two lands, the bead two lands long: 1 + 2 + 1
    d = ARC_POLY / (2.0 * ARC_POLY + 2.0 * r2)
    bead = path([s, (d, 1.0 - d)], arc((d, d), 1.0 - 2.0 * d, 90, 0), [e])
    # two beads side by side on the chamfer (reeded), each two lands long: 1 + 2 + 2 + 1
    d2 = 1.0 / (2.0 + 4.0 * r2 / ARC_POLY)
    c2 = (1.0 - 2.0 * d2) / 2.0
    double_bead = path(
        [s, (d2, 1.0 - d2)],
        arc((d2, 1.0 - d2 - c2), c2, 90, 0),
        arc((d2 + c2, 1.0 - d2 - 2.0 * c2), c2, 90, 0),
        [e],
    )
    double_cove = mirror(double_bead)  # two flutes with a ridge between them
    triple_step = stairs(3)
    # two steps whose nosings are rounded with a quarter of the tread; symmetric, so the inner corner is at 1/2
    stair_round = path(
        [s, (0.25, 1.0)],
        arc((0.25, 0.75), 0.25, 90, 0),
        [(0.5, 0.5), (0.75, 0.5)],
        arc((0.75, 0.25), 0.25, 90, 0),
        [e],
    )
    designed = {
        "Flat Chamfer": (flat_chamfer, 6.0),
        "Faceted": (faceted, 3.0),
        "Cavetto": (cavetto, 1.0),
        "Scotia": (scotia, 1.0),
        "Fillet and Cove": (fillet_and_cove, 6.0),
        "Double Cove": (double_cove, 6.0),
        "Reverse Ogee": (reverse_ogee, 1.0),
        "Roman Ogee": (roman_ogee, 6.0),
        "Bullnose": (bullnose, 6.0),
        "Thumbnail": (thumbnail, 5.0),
        "Bead": (bead, 4.0),
        "Double Bead": (double_bead, 6.0),
        "Triple Step": (triple_step, 6.0),
        "Stair Round": (stair_round, 2.0),
    }
    return {name: (resample(points), multiple) for name, (points, multiple) in designed.items()}


# name -> (SEGMENTS + 1 points from (0, 1) to (1, 0), segment multiple that puts a sample on every shoulder)
MOULDINGS: dict[str, tuple[list[Point], float]] = _mouldings()


def corners(points: list[Point], min_turn_deg: float = 10.0) -> list[int]:
    """Indices of the interior points where the path turns by more than `min_turn_deg`: the shoulders that one of
    Mesh Bevel's samples (by index) has to hit for them to stay sharp."""
    found = []
    for i in range(1, len(points) - 1):
        ax, ay = points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]
        bx, by = points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1]
        turn = math.degrees(abs(math.atan2(ax * by - ay * bx, ax * bx + ay * by)))
        if turn > min_turn_deg:
            found.append(i)
    return found
