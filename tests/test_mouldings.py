"""The edge mouldings as geometry, without Blender: ends, bounds, monotony and sharp shoulders on the samples."""

import math

from easytext_build import mouldings

# the turn between two chords of the tightest arc (radius 0.25, Stair Round) at the hand-over resolution
ARC_STEP_DEG = math.degrees(2.0 / mouldings.SEGMENTS / 0.25)


def test_every_type_is_listed_once_and_custom_is_last():
    assert len(set(mouldings.PROFILE_TYPES)) == len(mouldings.PROFILE_TYPES)
    assert mouldings.PROFILE_TYPES[-1] == "Custom"
    assert set(mouldings.PROFILE_TYPES) == set(mouldings.BUILT_IN) | set(mouldings.MOULDINGS)
    assert len(mouldings.MOULDINGS) >= 12


def test_mouldings_run_from_wall_to_cap_inside_the_unit_square():
    for name, (points, _multiple) in mouldings.MOULDINGS.items():
        assert points[0] == mouldings.START, name
        assert math.dist(points[-1], mouldings.END) < 1e-9, name
        assert all(-1e-9 <= x <= 1 + 1e-9 and -1e-9 <= y <= 1 + 1e-9 for x, y in points), name
        assert len(points) == mouldings.SEGMENTS + 1, name
        chords = [math.dist(a, b) for a, b in zip(points, points[1:], strict=False)]
        # equal chords within the corner-cutting of the fine arcs: index sampling is length sampling
        assert max(chords) - min(chords) < 1e-3 * max(chords), (name, "not equal chords")


def test_mouldings_are_monotone_for_the_uv_lookup():
    # .ET Text UV finds a bevel vertex by its distance to the cap (x) first: x must never step back, y never up
    for name, (points, _multiple) in mouldings.MOULDINGS.items():
        for (x0, y0), (x1, y1) in zip(points, points[1:], strict=False):
            assert x1 >= x0 - 1e-9 and y1 <= y0 + 1e-9, (name, (x0, y0), (x1, y1))


def test_shoulders_land_on_the_samples_of_the_segment_multiple():
    for name, (points, multiple) in mouldings.MOULDINGS.items():
        shoulders = mouldings.corners(points, min_turn_deg=ARC_STEP_DEG * 2.5)
        if multiple == 1.0:
            assert not shoulders, (name, shoulders)
            continue
        assert shoulders, name
        for index in shoulders:  # sample k of `multiple` segments sits at index k * SEGMENTS / multiple
            assert (index * multiple) % mouldings.SEGMENTS == 0, (name, index, multiple)


def test_reflection_and_stairs_helpers():
    assert mouldings.mirror([(0.0, 1.0), (0.3, 0.6), (1.0, 0.0)]) == [(0.0, 1.0), (0.4, 0.7), (1.0, 0.0)]
    assert mouldings.stairs(2) == [(0.0, 1.0), (0.5, 1.0), (0.5, 0.5), (1.0, 0.5), (1.0, 0.0)]
    assert abs(mouldings.length(mouldings.arc((0.0, 0.0), 1.0, 90, 0)) - mouldings.ARC_POLY) < 1e-12
    square = mouldings.resample([(0.0, 1.0), (0.0, 0.0), (1.0, 0.0)], 4)
    assert square == [(0.0, 1.0), (0.0, 0.5), (0.0, 0.0), (0.5, 0.0), (1.0, 0.0)]
