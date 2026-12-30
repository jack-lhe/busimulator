"""The floors of the small residences after the university's published plans: how many doors of students' rooms or flats each floor has,
and which rooms its residents share. The numbers are read from refs/survey/dorm-rooms.csv (one line for each published drawing), never typed here.

rows.py asks told() before it gives the rooms of a dormitory their use; _residences.py calls doors() when the private rooms are taken away.
A drawing says how many and of which kind. Where on the landing a door stands is ours (ESTIMATE): the drawings of the houses were counted, not
traced. A drawing of two houses together is shared out between them, half and half (ESTIMATE).
"""
import collections
import csv
import math
import pathlib

from ._checks import footprints, overlap

LIST = pathlib.Path(__file__).resolve().parents[2] / "refs/survey/dorm-rooms.csv"
BEDS = ("single", "double", "triple", "quad", "unmarked_studio")
Floor = collections.namedtuple("Floor", "flats doors washrooms kitchens lounges laundries")
W, GAP, FRONT = 0.76, 0.16, 0.62                            # a door that is added: its width, to the next one, what stays free before it


def _numbers(text):
    """The floors of a drawing as the game counts them: the 1st, at the front door, is 0, the basement -1."""
    for word in text.split():
        a, _, z = word.partition("-")
        if word == "B":
            yield -1
        elif a.isdigit():
            yield from range(int(a) - 1, int(z or a))


def _load():
    out = collections.defaultdict(dict)
    for r in csv.DictReader(LIST.open(encoding="utf8", newline="")):
        refs = r["building"].split()
        for i, ref in enumerate(refs):
            first = lambda n: (n + len(refs) - 1 - i) // len(refs)      # what is odd: a shared room to the first house, a door to the last
            last = lambda n: (n + i) // len(refs)
            n = {c: int(r[c] or 0) for c in (*BEDS, "bath", "kitchen", "living_or_lounge", "laundry", "powder_room", "shower_room")}
            total, flats = sum(n[c] for c in BEDS), r["marks"] == "flat"
            baths = n["bath"] + n["shower_room"]
            if flats or baths >= total:                     # each its own
                baths = 0
            new = Floor(flats, last(total), first(baths), 0 if flats else first(n["kitchen"]), 0 if flats else first(n["living_or_lounge"]), first(n["laundry"]))
            for k in _numbers(r["floors"]):
                old = out[ref].get(k)                       # two pages show other flats of the same floor: together
                out[ref][k] = Floor(flats and old.flats, *(a + b for a, b in zip(old[1:], new[1:]))) if old else new
    return dict(out)


TOLD = _load()


def told(ref, k):
    """What is published of floor k of a house, or None."""
    return TOLD.get(ref, {}).get(k)


def part(ref, k, i, n):
    """The same for house i of n that stand in one building of the map: what they share is dealt out."""
    t = told(ref, k)
    return t and t._replace(**{c: (getattr(t, c) + n - 1 - i) // n for c in ("washrooms", "kitchens", "lounges", "laundries")})


def _free(I, r, e, t0, t1, taken, gap=GAP, front=FRONT):
    """Is there room for a door on wall e of r from t0 to t1, and to stand before it?"""
    a, _, L, d, n = r.edge(e)
    if t0 < 0.1 or t1 > L - 0.1 or any(x[0] - gap < t1 and t0 < x[1] + gap for x in r.openings[e]):
        return False
    P = lambda t, s: (a[0] + d[0] * t + n[0] * s, a[1] + d[1] * t + n[1] * s)
    before = [P(t0, 0.03), P(t1, 0.03), P(t1, front), P(t0, front)]
    if not all(r.holds(p) for p in before):
        return False
    return not any(y0 < r.y + 2.0 and y1 > r.y + 0.05 and overlap(before, ring) for ring, y0, y1 in taken)


def doors(I, closed):
    """Make the shut doors on every floor as many as the plan tells. closed: {k: [(ring, was it somebody's room)]}, the rooms taken away."""
    left = {}
    for k in sorted({r.k for r in I.rooms}):
        t = told(I.b.ref, k)
        if not t:
            continue
        here = [o for o in I.ports if o.kind == "shut" and o.b is None and o.a.k == k]
        behind = {}
        for o in here:
            p = ((o.pa[0][0] + o.pa[1][0]) / 2 - o.n[0] * 0.5, (o.pa[0][1] + o.pa[1][1]) / 2 - o.n[1] * 0.5)
            behind[o] = next((own for ring, own in closed.get(k, ()) if _inside(ring, p)), 0)
        while len(here) > t.doors:                          # first what was a closet or a bath, then the narrow ones
            o = min(here, key=lambda o: (behind[o], o.w))
            here.remove(o)
            I.ports.remove(o)
            o.a.openings[o.ea] = [x for x in o.a.openings[o.ea] if x[4] is not o]
        if len(here) < t.doors:
            _add(I, k, here, t.doors - len(here), closed.get(k, ()))
        n = sum(o.kind == "shut" and o.b is None and o.a.k == k for o in I.ports)
        if n != t.doors:
            left[k] = (n, t.doors)
    return left


def _inside(ring, p):
    from ._facade import _inside as inside
    return inside(ring, p)


def _add(I, k, here, n, closed):
    how = next((o.made for o in I.ports if o.made.get("leaf")), {})
    look = dict(leaf=how.get("leaf") or "door_panel", frame=how.get("frame") or "trim_white", style="panel" if how.get("style") in ("half", "glass", "vision") else how.get("style"))
    halls = [r for r in I.rooms if r.k == k and r.o["use"] != "lift" and _circulation(r)]
    zones = [(q, y0, y1) for q, y0, y1, _ in I.zones]
    solids = [x[:3] for x in I.solids]
    while n:
        pieces = [(q, y0, y1) for p in I.placed if p["room"] in halls for q, y0, y1 in footprints(I.kit, p)]
        w = W                                               # a door is worth more than a bench, and a narrow one more than none
        best = _place(I, k, halls, closed, pieces + zones + solids) or _place(I, k, halls, closed, zones + solids)
        if not best:
            w = 0.68
            best = _place(I, k, halls, closed, zones + solids, w, 0.13, 0.5)
        if not best:
            return
        _, r, e, t = best
        a, _, _, d, m = r.edge(e)
        P = lambda s, z: (a[0] + d[0] * s + m[0] * z, a[1] + d[1] * s + m[1] * z)
        spot, wide = [P(t - w / 2, 0.03), P(t + w / 2, 0.03), P(t + w / 2, FRONT), P(t - w / 2, FRONT)], [P(t - w / 2 - 0.1, -0.05), P(t + w / 2 + 0.1, -0.05), P(t + w / 2 + 0.1, 0.12), P(t - w / 2 - 0.1, 0.12)]
        I.placed = [p for p in I.placed if p["room"] is not r or p["how"] == "ceiling" or not (any(overlap(spot, q) and y0 < r.y + 2.0 for q, y0, y1 in footprints(I.kit, p)) or overlap(wide, _drawn(I.kit, p), 0.005))]
        o = I.shut_door(r, e, a[0] + d[0] * t if abs(d[0]) >= abs(d[1]) else a[1] + d[1] * t, w=w, h=min(2.05, r.h - 0.1), **look)
        o.made = dict(how)
        n -= 1


def _drawn(kit, p):
    """The outline on the plan of what is drawn of a piece."""
    x0, x1, _, _, z0, z1 = kit.parts[p["part"]].box_
    c, s = math.cos(math.radians(p["rot"])), math.sin(math.radians(p["rot"]))
    return [(p["u"] + x * c + z * s, p["v"] + x * s - z * c) for x, z in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]


def _place(I, k, halls, closed, taken, w=W, gap=GAP, front=FRONT):
    """The best free place for a door on this floor, (how far from the next one, room, wall, metres along it), or None."""
    best = None
    for r in halls:
        for e in range(len(r.ring)):
            a, _, L, d, m = r.edge(e)
            t = 0.1
            while t + w < L - 0.1:
                if _free(I, r, e, t, t + w, taken, gap, front):
                    p = lambda s: (a[0] + d[0] * (t + w / 2) - m[0] * s, a[1] + d[1] * (t + w / 2) - m[1] * s)
                    if any(_inside(ring, p(0.45)) for ring, _ in closed):          # there has to be somewhere it leads
                        q = p(0)
                        far = min([math.dist(q, ((o.pa[0][0] + o.pa[1][0]) / 2, (o.pa[0][1] + o.pa[1][1]) / 2)) for o in I.ports if o.a.k == k and o.kind != "window"] or [9.0])
                        if best is None or far > best[0]:
                            best = far, r, e, t + w / 2
                t += 0.08
    return best


def _circulation(r):
    from ._residences import label
    return label(r.name) in ("landing", "hall", "stair hall", "entrance hall", "passage", "back passage", "corridor", "cellar stairs", "attic landing", "lobby")
