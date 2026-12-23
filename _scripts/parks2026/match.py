"""Match Strava runs against every OpenStreetMap park in Toronto.

Distances are metres from the GPS trace to the park polygon (0 = went inside).
"""
import json, math, os, sys
from collections import defaultdict
from shapely import STRtree
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import polygonize, unary_union

CACHE = os.path.expanduser("~/Documents/strava_sync/cache")
LAT0, LNG0 = 43.70, -79.38
KX, KY = math.cos(math.radians(LAT0)) * 111320, 111120
EDGE_M = 25      # trace this close to the boundary counts: far sidewalk of a wide street
MIN_M = 20       # ...for at least this much running, so a stray GPS point does not count
GAP_M = 60       # a longer jump between GPS points is a dropout, not a path
MERGE_M = 150    # same-named pieces this close are one park split by a road


def xy(lat, lng):
    return ((lng - LNG0) * KX, (lat - LAT0) * KY)


def rings(members, role):
    ls = [LineString([xy(p["lat"], p["lon"]) for p in m["geometry"]]) for m in members
          if m["type"] == "way" and (m.get("role") or "outer") == role and len(m.get("geometry", [])) > 1]
    return unary_union(list(polygonize(unary_union(ls)))) if ls else Polygon()


def geom(e):
    if e["type"] == "relation":
        return rings(e["members"], "outer").difference(rings(e["members"], "inner"))
    pts = [xy(p["lat"], p["lon"]) for p in e["geometry"]]
    return Polygon(pts).buffer(0) if len(pts) > 3 else Polygon()


def load_parks():
    city = geom(json.load(open(f"{CACHE}/osm_toronto.json"))["elements"][0])
    named, parks = defaultdict(list), []
    for e in json.load(open(f"{CACHE}/osm_parks.json"))["elements"]:
        g, t = geom(e), e["tags"]
        if g.is_empty or t.get("access") == "private":
            continue
        inside = g.intersection(city).area
        if inside < 0.5 * g.area and inside < 50000:
            continue
        rec = {"name": t.get("name"), "geom": g, "ids": [f"{e['type']}/{e['id']}"]}
        (named[rec["name"]] if rec["name"] else parks).append(rec)
    for recs in named.values():          # join pieces of one park, keep namesakes apart
        while recs:
            cur = recs.pop()
            grew = True
            while grew:
                grew = False
                for r in recs[:]:
                    if r["geom"].distance(cur["geom"]) <= MERGE_M:
                        cur["geom"] = unary_union([cur["geom"], r["geom"]])
                        cur["ids"] += r["ids"]
                        recs.remove(r)
                        grew = True
            parks.append(cur)
    return city, parks


def traces(runs):
    for r in runs:
        pts, seg, out = [xy(*p) for p in r["latlng"]], [], []
        for p in pts:
            if seg and math.dist(seg[-1], p) > GAP_M:
                if len(seg) > 1:
                    out.append(seg)
                seg = []
            seg.append(p)
        if len(seg) > 1:
            out.append(seg)
        yield r, MultiLineString(out)


def match(runs, parks):
    """Adds dist (closest approach), inside_m and visits (dates) to each park."""
    lines = [(r, s) for r, ml in traces(runs) for s in ml.geoms]
    tree = STRtree([s for _, s in lines])
    for p in parks:
        g, dates, by_day = p["geom"], set(), {}
        p["dist"], p["inside_m"], p["near_m"] = 1e9, 0, 0
        zone = g.buffer(EDGE_M)
        for i in tree.query(g.buffer(200)):
            r, s = lines[i]
            d = s.distance(g)
            p["dist"] = min(p["dist"], d)
            if d <= EDGE_M:
                dates.add((r["date"], r["id"] if "id" in r else id(r)))
                m = s.intersection(zone).length
                p["near_m"] += m
                by_day[r["date"]] = by_day.get(r["date"], 0) + m
                p["inside_m"] += s.intersection(g).length
        p["visits"] = sorted(d for d, _ in dates)
        p["hit"] = p["near_m"] >= MIN_M
        total, p["first"] = 0, None  # the day the park started to count
        for day in sorted(by_day):
            total += by_day[day]
            if total >= MIN_M:
                p["first"] = day
                break
    return parks
