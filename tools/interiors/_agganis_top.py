"""The 26th floor of 33 Harry Agganis Way: a hall for events with glass on three sides, drawn by hand at its size.

The walls, columns, stairs, lifts and tables are read off the drawing the university publishes for whoever books the hall (the scale is that
of the tables, whose sizes are written on them); laid on the outline of the tower it meets the lifts, the corridor and both stairs of the
floors below to 0.4 m. The wall of boards with the screen, the carpet, the round tables and the panels of the ceiling are read off the
published photographs. What is an ESTIMATE all the same stands in refs/survey/stuvi-inside.md.

    the hall      thirteen tables in a U, open toward the screen; behind the northern stair a strip with round tables
    the gallery   along the river, from the hall to the way in
    the core      lifts, a corridor, a pantry, two washrooms, the western stair; two stores stay shut
"""
import math

from . import _dorm_floor_rooms as _shared, _dorm_rooms as R, _sets
from ._dress import Dress

FT = 0.3048
Y, H = 80.05, 3.9                                                      # the floor; the ceiling is an ESTIMATE after the photograph
WOOD, GREY, CLOTH = "#C08A52", "#6E747A", "#59636E"
BOARDS, CARPET = "dw_maple_panel", "dw_carpet_umber"
U0, U1, V0, V1 = 53.76, 66.72, 15.7, 30.85                             # the hall proper: wall of the screen, stair; street, river
COLUMNS = [(u, 16.1) for u in (72.3, 67.3, 62.2, 57.1, 52.0)] + [(u, 30.45) for u in (72.3, 67.3, 62.2, 57.1, 52.0, 47.0, 41.9, 37.6)] + [(76.35, 20.4), (76.35, 26.7)]
LONG, SHORT = 8 * FT, 6 * FT
# the U: (middle, turn, length) of each table; four and three chairs stand on its outside
_run = lambda a, sizes: [(a + sum(sizes[:i]) + w / 2, w) for i, w in enumerate(sizes)]
TABLES = [(u, v, rot, w) for v, rot in ((17.97, 180), (28.43, 0)) for u, w in _run(55.1, (SHORT, LONG, LONG, LONG))] + [(64.67, v, 270, w) for v, w in _run(17.41, (LONG, LONG, SHORT, LONG, LONG))]


def top(I, b, k, stairs, cars, look):
    """The rooms of storey k. stairs, cars: what raise_floors() has brought up to here; the lift gets one stop more."""
    I.floor(k, y=Y, h=H, label=str(k + 2))
    room = lambda name, shape, use=None, **o: I.room(f"{name} {k}", k, **({"rect": shape} if isinstance(shape[0], (int, float)) else {"poly": shape}), use=use or name, lamps="always", **o)
    fine = dict(floor_mat=CARPET, wall_mat="#ECE7DB/plaster", ceil_mat="ceiling_white", skirting="trim_grey", window_trim="trim_grey")
    plain = dict(floor_mat="vinyl_grey", wall_mat="paint_white", ceil_mat="ceiling_white", skirting="trim_grey", h=2.7, windows=False)
    wet = dict(plain, floor_mat="tile_grey", wall_mat="#E6E8E6/plaster")
    hall = room("event hall", [(47.36, V0), (U1, V0), (U1, V1), (U0, V1), (U0, 17.44), (47.36, 17.44)], **dict(fine, walls={3: BOARDS}))
    strip = room("lounge", [(U1 + 0.12, V0), (72.8, V0), (72.8, 18.45), (76.75, 18.45), (76.75, V1), (U1 + 0.12, V1), (U1 + 0.12, 24.27), (73.12, 24.27), (73.12, 21.63), (U1 + 0.12, 21.63)], **fine)
    gallery = room("gallery", (37.2, 28.75, U0 - 0.12, V1), use="lounge", **dict(fine, h=3.2))
    way = room("corridor", [(36.1, 22.42), (51.08, 22.42), (51.08, 23.64), (49.0, 23.64), (49.0, 25.8), (46.3, 25.8), (46.3, 23.64), (43.65, 23.64), (44.65, 28.63), (41.65, 28.63), (41.65, 23.64), (36.1, 23.64)], **dict(fine, h=2.8, windows=False))
    lifts = room("lift hall", (41.26, 9.76, 44.24, 22.3), **dict(fine, h=2.8, floor_mat="dw_sand_tile", windows=False))
    pantry = room("pantry", [(48.1, 17.56), (53.64, 17.56), (53.64, 23.64), (51.2, 23.64), (51.2, 22.3), (48.1, 22.3)], use="shared kitchen", **plain)
    wash = [room("washroom", [(49.12, 23.76), (51.15, 23.76), (51.15, 28.63), (47.72, 28.63), (47.72, 25.92), (49.12, 25.92)], **wet),
            room("washroom (2)", [(43.82, 23.76), (46.18, 23.76), (46.18, 25.92), (47.6, 25.92), (47.6, 28.63), (44.8, 28.63)], use="washroom", **wet)]
    stair_n = room("stair hall", (66.96, 21.81, 72.94, 24.09), **dict(plain, h=2.8))
    stair_w = room("stair hall (2)", [(38.04, 23.76), (38.04, 28.34), (32.46, 28.34), (32.46, 25.86), (36.36, 25.86), (36.36, 23.76)], use="stair hall", **dict(plain, h=2.8))
    # ---- from one to the other
    for at, w in ((18.66, 5.5), (27.56, 6.2)):
        I.opening(hall, strip, at=at, w=w, h=3.3, frame=None)
    I.opening(hall, gallery, at=29.8, w=1.8, h=2.9, frame="trim_grey"), I.opening(gallery, way, at=43.1, w=2.7, h=2.5, frame="trim_grey")
    wood = dict(leaf=look["leaf"], frame=look["frame"])
    I.door(lifts, way, at=42.75, w=1.7, h=2.15, leaves=2, style="glass", glazed=0.6, **wood)
    I.door(hall, pantry, at=49.7, w=0.95, h=2.1, style="vision", glazed=0.2, **wood), I.door(pantry, way, at=23.0, w=0.9, h=2.1, style="flush", **wood)
    for r in wash:
        I.door(way, r, at=24.8, w=0.85, h=2.05, style="flush", **wood)
    I.door(stair_n, strip, at=67.55, w=0.9, h=2.05, style="flush", **wood), I.door(stair_w, way, at=37.2, w=0.9, h=2.05, style="flush", **wood)
    I.shut_door(way, 10, 39.9, w=0.86, h=2.05, style="flush", **wood), I.shut_door(pantry, 2, 52.4, w=0.86, h=2.05, style="flush", **wood)
    for key, r, rect, up in (("stair n", stair_n, (68.0, 21.85, 72.5, 24.05), "right"), ("stair w", stair_w, (32.5, 25.95, 36.6, 28.3), "left")):
        I.stair(stairs[key][1], r, rect, up=up, kind="dogleg", mat=look["steps"], rail=look["rail"])
    cars["lift hall"][1].append((k, lifts, "right"))
    for wall, at in (("right", 15.45), ("left", 12.95), ("left", 15.45), ("left", 18.15)):
        I.wall_put(lifts, "lift_front", wall, at)
    # ---- what stands in them
    for r in (hall, strip, gallery):
        for u, v in COLUMNS:
            if r.holds((u, v)):
                _column(I, r, u, v)
    rng = b.rng("agganis top")
    _hall(I, hall, rng), _strip(I, strip, rng), _gallery(I, gallery, rng)
    here = lambda r: Dress(I, r, b.rng(f"agganis top {r.name}"), {**_sets.LOOK, "wood": WOOD, "cloth": GREY, "cloth2": CLOTH})
    _pantry(I, pantry)
    for r in wash:
        _sets.washroom(here(r), 2, 0)
    for u in (42.0, 43.5):
        for v in (11.4, 14.4, 17.4, 20.4):
            I.ceil_put(lifts, "downlight", u, v)
    I.sign(lifts, "front", 42.75, 1.9, 1.0, 0.24, "FLOOR 26"), I.put(lifts, "bin_recycling", 41.7, 21.6, 90)
    I.sign(way, 3, 24.8, 1.5, 0.24, 0.16, "WC"), I.sign(way, 5, 24.8, 1.5, 0.24, 0.16, "WC")
    for r, what in ((way, "corridor"), (stair_n, "stair hall"), (stair_w, "stair hall")):
        _shared.furnish(I, r, what, b.rng(f"agganis top {r.name}"), look)
    for r in (hall, strip, gallery, pantry):
        R.ends(here(r))


def _column(I, r, u, v):
    I.item(r, (u - 0.3, v - 0.3, 0, u + 0.3, v + 0.3, r.h), "#F0EFEC/plaster", skip="+y")
    I.item(r, (u - 0.32, v - 0.32, 0, u + 0.32, v + 0.32, 0.1), "trim_grey", solid=False)


def _panels(I, r, us, vs):
    """The ceiling: large white panels with dark joints, and thin lamps in rows between them."""
    m, y = I.mesh(r), r.y + r.h
    for u in us:
        m.box("trim_grey", u - 0.015, y - 0.012, min(vs), u + 0.015, y, max(vs), "+y")
    for v in vs:
        m.box("trim_grey", min(us), y - 0.012, v - 0.015, max(us), y, v + 0.015, "+y")
    for a, c in zip(vs, vs[1:]):
        for u0, u1 in zip(us, us[1:]):
            I.ceil_put(r, "strip_light", (u0 + u1) / 2, (a + c) / 2, 0)


def _hall(I, r, rng):
    for u, v, rot, w in TABLES:
        I.put(r, "table_folding" if w == SHORT else "table_folding_long", u, v, 0 if rot != 270 else 90, tint="#E9E6DE")
        n = 3 if w == SHORT else 4
        for i in range(n):
            t = (i - (n - 1) / 2) * 0.6
            du, dv = {0: (t, 0.68), 180: (t, -0.68), 270: (0.68, t)}[rot]
            I.put(r, "th_chair_event", u + du, v + dv, rot + rng.uniform(-5, 5), tint=CLOTH)
    I.wall_put(r, "screen_projection", 3, 23.2, y=0.35)
    I.put(r, "lectern_media", 54.9, 20.4, 90, tint=WOOD)
    for v in (20.0, 26.4):                                              # a loudspeaker each side of the screen
        I.item(r, (U0 + 0.03, v - 0.32, 2.85, U0 + 0.4, v + 0.32, 3.2), "#D9D9D6", solid=False)
    for u, v, rot, what in ((56.0, 17.97, 180, "papers"), (59.4, 28.43, 0, "laptop"), (64.67, 21.2, 270, "laptop"), (64.67, 25.4, 270, "papers"), (61.7, 17.97, 180, "mug")):
        I.put(r, what, u, v, rot, y=0.745, loose=True)
    _panels(I, r, [54.2, 57.2, 60.2, 63.2, 66.2], [17.6, 20.6, 23.6, 26.6, 29.6])


def _round(I, r, rng, u, v, n=4, start=45):
    I.put(r, "table_round", u, v, 0, tint=WOOD)
    for i in range(n):
        a = math.radians(start + 360 * i / n)
        I.put(r, "auto_shell", u + 1.0 * math.sin(a), v + 1.0 * math.cos(a), start + 360 * i / n + rng.uniform(-8, 8), tint=GREY)


def _strip(I, r, rng):
    for u, v in ((69.9, 18.6), (74.9, 22.9), (69.8, 27.3), (74.5, 28.3)):
        _round(I, r, rng, u, v)
    for u, v in ((69.9, 18.6), (69.8, 27.3), (74.9, 20.8), (74.9, 24.6), (74.5, 28.3)):
        I.ceil_put(r, "strip_light", u, v, 0)


def _gallery(I, r, rng):
    for u in (39.7, 44.4, 49.5):                                       # places to look out over the river
        I.put(r, "table_high", u, 30.1, 0, tint=WOOD)
    for u in (38.8, 41.4, 44.0, 46.6, 49.2, 51.8):
        I.ceil_put(r, "downlight", u, 29.8)


def _pantry(I, r):
    I.wall_put(r, "kitchen_run", 1, 20.0, tint="#E9E6DF", tint2=GREY), I.wall_put(r, "fridge", 1, 22.7)
    I.put(r, "bin_recycling", 48.5, 19.0, 90)
    for v in (19.2, 21.4):
        I.ceil_put(r, "strip_light", 50.9, v, 0)
