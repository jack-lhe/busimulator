#!/usr/bin/env python3
"""The floors of the large halls against the plans the university publishes: the doors and shared rooms of every sheet that the baker
draws (tools/interiors/_dorm_sheets*.py), counted against refs/survey/dorm-rooms.csv, and whether the parts of a sheet hang together.

    python3 tools/test_dorm_floors.py

Where a door leads to one bedroom the numbers of singles, doubles, triples and quads must be the published ones. Where it leads to a
suite or a flat the plan counts its bedrooms, so here the doors are counted on the drawing itself (FLATS). No baking: a second.
The ninth floor of the old hotel is drawn by hand: NINTH is what was measured, and the building as it is baked is held against it.
"""
import collections
import csv
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from interiors import _dorm_sheets as W, _dorm_sheets_east as E  # noqa: E402
from interiors._dorm_floors import holds, ring_of, side_of  # noqa: E402

SHUT = 5                                                     # KINDS of src/interiors-data.js
BEDS = {"single": 1, "double": 2, "triple": 3, "quad": 4}
SHARED = {"bath": "washroom", "living_or_lounge": "lounge", "laundry": "laundry"}
half = lambda sheet, tag: {**sheet, "rooms": {k: r for k, r in sheet["rooms"].items() if k.startswith(tag + " ") or k == f"lift hall {tag}"},
                           "doors": {n: [p for p in ps if (p[0] < 60) == (tag == "a")] for n, ps in sheet["doors"].items()}}

# (residence, floors in the csv): the sheet. The four columns are the bedrooms by number of beds.
ROOMS = {
    ("the-towers", "2"): E.TOWERS["2"], ("the-towers", "3-9"): E.TOWERS["a"],
    ("575-commonwealth-avenue", "2"): E.MOTOR["2"], ("575-commonwealth-avenue", "3-6"): E.MOTOR["a"], ("575-commonwealth-avenue", "7"): E.MOTOR["7"],
    ("warren-towers", "5"): half(E.WARREN["5"], "c"), ("warren-towers", "6-18"): half(E.WARREN["a"], "c"), ("warren-towers-a-fairfield", "typical"): half(E.WARREN["a"], "a"),
}
# doors to suites and flats, counted on the drawings
FLATS = {
    "610 Beacon": [(E.WEDGE, {2: 21, 3: 24, 4: 25, 5: 19, 6: 21, 7: 21, 8: 21, 9: 20})], "Kilachand": [(E.HOTEL, {2: 16, 3: 17, 4: 16, 5: 17, 6: 17, 7: 17, 8: 15})],
    "1019 Commonwealth": [(E.AVENUE, {"a": 9, "5": 9})], "33 Harry Agganis": [(E.AGGANIS, {"a": 10, "20": 5, "21": 4})], "14 Buswell": [({"a": E.COURT}, {"a": 16})], "22 and 24 Buswell": [(E.WELL, {"1": 12, "a": 12})],
}
# the ninth floor of the old hotel: room, its clear width and depth in metres off the architect's drawing (refs/survey/kilachand-ninth.md); the drawing is
# good to 0.2 m, and it draws a wall as a line in the middle of the wall
NINTH = {"lounge": (12.6, 15.4), "lounge (2)": (17.3, 6.0), "study bar": (17.3, 2.6), "meeting room": (6.6, 3.4), "meeting room (2)": (3.6, 3.4), "meeting room (3)": (6.8, 3.4),
         "seminar room": (9.3, 8.6), "quiet study room": (5.9, 4.4), "music room": (4.7, 4.5)}
bad, good = [], 0


def check(ok, what):
    global good
    if ok:
        good += 1
    else:
        bad.append(what)


def together(name, s):
    """Every room of a sheet can be walked to from a lift, every way lies on the walls of both its rooms, every stair in its hall."""
    rings = {k: ring_of(shape) for k, (_, shape) in s["rooms"].items()}
    far = lambda p, ring: min(math.dist(p, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)) for a, b in zip(ring, ring[1:] + ring[:1]) for t in [min(max(((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (math.dist(a, b) ** 2), 0), 1)])
    for a, b, p, _ in s["ways"]:
        check(far(p, rings[a]) < 0.12 and far(p, rings[b]) < 0.12, f"{name}: the way {a} - {b} at {p} is not on both walls")
    for k, ((u0, v0, u1, v1), _) in s["stairs"].items():
        check(all(holds(rings[k], p) for p in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))), f"{name}: the flights of {k} leave their hall")
    for r, k in s["lifts"]:
        check(side_of(r, rings[k]) is not None, f"{name}: a lift beside its hall")
    halls = [rings[k] for k, (what, _) in s["rooms"].items() if what in ("corridor", "lift hall")]
    for n, ps in s["doors"].items():
        for p in ps:
            check(min(far(p, h) for h in halls) < 0.75, f"{name}: no corridor at the door {p} ({n})")
        check(len(set(ps)) == len(ps), f"{name}: a door twice ({n})")
    todo = [k for _, k in s["lifts"]] or [k for k in s["stairs"] if k.startswith("front")]      # (two houses side by side)
    seen = set(todo)
    while todo:
        k = todo.pop()
        for a, b, *_ in s["ways"]:
            for q in ((b,) if a == k else (a,) if b == k else ()):
                if q not in seen:
                    seen.add(q), todo.append(q)
    check(seen == set(rings), f"{name}: nobody gets from the lift to {sorted(set(rings) - seen)}")


rows = list(csv.DictReader(open(ROOT / "refs/survey/dorm-rooms.csv", encoding="utf8")))
west = {"claflin": W.CLAFLIN, "sleeper": W.SLEEPER, "rich": W.RICH}
for r in rows:
    key = r["residence"], r["floors"]
    s = ROOMS.get(key)
    if s is None:
        hall = next((h for n, h in west.items() if n in key[0]), None)
        if hall is None:
            continue
        want = tuple(int(r[c]) for c in BEDS)
        fits = [s for s in hall.values() if tuple(len(s["doors"].get(n, [])) for n in BEDS.values()) == want]
        check(fits, f"{key}: no sheet with {want} rooms of 1, 2, 3 and 4 beds")
        continue
    for c, n in BEDS.items():
        check(len(s["doors"].get(n, [])) == int(r[c]), f"{key}: {len(s['doors'].get(n, []))} {c} rooms, published {r[c]}")
    whats = [w for w, _ in s["rooms"].values()]
    for c, what in SHARED.items():
        if c == "bath" and key[0].startswith("575") or not int(r[c] or 0):       # there every room has its own; or not marked on the plan
            continue
        check(whats.count(what) == int(r[c]), f"{key}: {whats.count(what)} {what}, published {r[c]}")
for name, ((sheets, want),) in FLATS.items():
    for k, n in want.items():
        check(len(sheets[k]["doors"]["flat"]) == n, f"{name} {k}: {len(sheets[k]['doors']['flat'])} doors, on the plan {n}")
for r in rows:
    if r["residence"].startswith("580-") and r["floors"] != "1":
        check(len(E.STUDIOS["doors"]["studio"]) == int(r["unmarked_studio"]), "580: the studios of a floor")
from interiors.stuvi import homes_at  # noqa: E402
for r in rows:
    if r["residence"] == "10-buick-street":
        a, _, z = r["floors"].partition("-")
        for n in range(int(a), int(z) + 1) if z else map(int, a.split()):
            flats = sum(map(len, homes_at(n)[0].values()))
            living = int(r["living_or_lounge"])
            check(living <= flats <= living + 2, f"10 Buick {n}: {flats} doors for {living} living rooms")
            check(flats == {1: 5, 2: 16, 10: 12, 12: 12, 14: 12, 11: 14, 13: 14, 15: 14, 16: 6, 17: 7}.get(n, 17), f"10 Buick {n}: {flats} doors")
for name, sheets in {**{n: h for n, h in west.items()}, "towers": E.TOWERS, "575": E.MOTOR, "warren": E.WARREN, "610": E.WEDGE, "kilachand": E.HOTEL, "1019": E.AVENUE, "580": {"a": E.STUDIOS}, "14 buswell": {"a": E.COURT}, "22 and 24 buswell": E.WELL, "33 agganis": E.AGGANIS}.items():
    for k, s in sheets.items():
        together(f"{name} {k}", s)
raw = gzip.decompress((ROOT / "public/interiors/way-29863053.bin").read_bytes())
hotel = json.loads(raw[8:8 + int.from_bytes(raw[4:8], "little")])
top = {r[1][:-2]: (n, r) for n, r in enumerate(hotel["rooms"]) if r[0] == 8}
for name, size in NINTH.items():
    us, vs = (top[name][1][6][i::2] for i in (0, 1))
    for got, want in zip((max(us) - min(us), max(vs) - min(vs)), size):
        check(-0.7 < got - want < 0.35, f"the ninth floor: {name} is {got:.2f} m, measured {want}")
for lift, stops in hotel["lifts"]:
    check([hotel["floors"][s[0]][3] for s in stops][-1] == "9", f"the {lift} lift does not go up to the ninth floor")
for name, (n, _) in top.items():
    check(any(n in p[1:3] for p in hotel["ports"]), f"the ninth floor: nobody gets into {name}")
# the small residences, as they are baked: on every floor so many shut doors as rooms or flats are published, and the rooms its residents share
from interiors import _house_floors as H, _residences  # noqa: E402
# {(house, floor): doors there are} where the walls of the landing have no room for all of them, or the game's floor is drawn otherwise
SHORT = {
    ("relation/9679559", 0): 1,  # of 2
    ("relation/9679567", -1): 1,  # of 2
    ("relation/9679568", -1): 1,  # of 2
    ("relation/9685886", 2): 3,  # of 4
    ("relation/9685891", -1): 1,  # of 3
    ("relation/9685955", 0): 1,  # of 2
    ("relation/9685957", 0): 1,  # of 3
    ("relation/9685959", 0): 1,  # of 3
    ("relation/9685963", 1): 3,  # of 4
    ("relation/9685965", 0): 4,  # of 6
    ("relation/9685965", 1): 5,  # of 6
    ("relation/9685965", 2): 4,  # of 5
    ("relation/9685965", 3): 4,  # of 5
    ("relation/9685993", 0): 1,  # of 3
    ("relation/9685994", 0): 1,  # of 2
    ("relation/9686001", 3): 3,  # of 4
    ("relation/9686004", 0): 1,  # of 2
    ("relation/9686016", 0): 1,  # of 2
    ("relation/9686023", 0): 1,  # of 2
    ("way/29635363", 0): 2,  # of 4
    ("way/29680834", 1): 14,  # of 30
    ("way/29680834", 2): 14,  # of 30
    ("way/29680872", 0): 5,  # of 6
}
floors, houses, missing, shared = 0, 0, collections.Counter(), collections.Counter()
for ref, told in sorted(H.TOLD.items()):
    if _residences.RESIDENCES.get(ref, (0, 0))[1] != "house":
        continue
    houses += 1
    raw = gzip.decompress((ROOT / f"public/interiors/{ref.replace('/', '-')}.bin").read_bytes())
    j = json.loads(raw[8:8 + int.from_bytes(raw[4:8], "little")])
    at = {f[0]: n for n, f in enumerate(j["floors"])}
    for k, t in sorted(told.items()):
        if k not in at or not any(r[0] == at[k] for r in j["rooms"]):
            missing[ref] += 1
            continue
        floors += 1
        here = {n for n, r in enumerate(j["rooms"]) if r[0] == at[k]}
        n = sum(p[0] == SHUT and p[1] in here and p[2] < 0 for p in j["ports"])
        check(n == SHORT.get((ref, k), t.doors), f"{ref} floor {k}: {n} doors of rooms or flats, published {t.doors}")
        names = [_residences.label(j["rooms"][n][1]) for n in here]
        for what, want in (("washroom", t.washrooms), ("shared kitchen", t.kitchens), ("laundry", t.laundries)):
            shared[what, "published"] += want
            shared[what, "built"] += min(want, names.count(what))
print(f"small residences: {floors} floors of {houses} houses, {len(SHORT)} of them short of a door; {sum(missing.values())} published floors the game's house has not; "
      + ", ".join(f"{shared[w, 'built']} of {shared[w, 'published']} {w}s" for w in ("washroom", "shared kitchen", "laundry")))
print(*bad, sep="\n")
print(f"{good} checks passed" + (f", {len(bad)} FAILED" if bad else ""))
sys.exit(bool(bad))
