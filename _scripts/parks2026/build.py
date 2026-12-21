"""Build the Toronto parks map: every OSM park, coloured if a run went past or through it.

Usage: uv run --with requests --with shapely python _scripts/parks2026/build.py
Pulls new runs from Strava first (cached, see ../runs2026/build_data.py), then writes
assets/parks2026/data.json. OSM inputs are cached in ~/Documents/strava_sync/cache
(osm_parks.json, osm_toronto.json); delete those and re-download to refresh parks.
"""
import json, math, os, random, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runs2026"))
from build_data import GTA, fetch_runs
from match import CACHE, load_parks, match, traces, xy
from shapely.geometry import LineString, Point


def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]


def lines(g):
    return [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length > 0]


def ints(coords):  # y grows downward for the canvas
    return [v for x, y in coords for v in (round(x), round(-y))]


def in_gta(r):
    if len(r["latlng"]) < 2:
        return False
    lat, lng = r["latlng"][len(r["latlng"]) // 2]
    return GTA[0] <= lat <= GTA[1] and GTA[2] <= lng <= GTA[3]


def privacy_zone(runs, radius=350):
    """Circle where drawn traces are hidden: around the spot most runs start/end (home),
    shifted by a random offset kept only in the local cache, so the circle's centre isn't home.
    Park matching still uses the full traces."""
    ends = [xy(*r["latlng"][i]) for r in runs for i in (0, -1)]
    hub = max(ends, key=lambda e: sum(math.dist(e, f) < 150 for f in ends))
    near = [e for e in ends if math.dist(e, hub) < 150]
    hx, hy = statistics.median(e[0] for e in near), statistics.median(e[1] for e in near)
    path = f"{CACHE}/privacy_offset.json"
    if not os.path.exists(path):
        a, d = random.uniform(0, 2 * math.pi), random.uniform(80, 180)
        json.dump([d * math.cos(a), d * math.sin(a)], open(path, "w"))
    dx, dy = json.load(open(path))
    return Point(hx + dx, hy + dy).buffer(radius)


def main(out):
    runs = [r for r in fetch_runs() if in_gta(r)]
    city, parks = load_parks()
    match(runs, parks)
    near = city.buffer(1500)
    hide = privacy_zone(runs)

    def ways(name, keep, eps):
        res = []
        for w in json.load(open(f"{CACHE}/osm_{name}.json"))["elements"]:
            g = w.get("geometry") or []
            if len(g) > 1 and keep(w.get("tags", {}).get("highway")):
                l = LineString([xy(p["lat"], p["lon"]) for p in g]).intersection(near)
                res += [ints(s.simplify(eps).coords) for s in lines(l)]
        return res

    # v = order of first visit (1 = first day, higher = more recent); no dates are written
    days = sorted({p["visits"][0] for p in parks if p["hit"]})
    rank = {d: i + 1 for i, d in enumerate(days)}
    recs = []
    for p in sorted(parks, key=lambda p: -p["geom"].area):
        rings = [ints(r.coords) for q in polys(p["geom"].simplify(2)) for r in (q.exterior, *q.interiors)]
        rec = {"n": p["name"], "a": round(p["geom"].area / 1e4, 2), "p": rings}
        if p["hit"]:
            rec |= {"v": rank[p["visits"][0]], "i": int(p["inside_m"] >= 20)}
        recs.append(rec)
    data = {
        "runs": len(runs), "parks": recs,
        "city": [ints(q.exterior.simplify(15).coords) for q in polys(city)],
        "lake": ways("lake", lambda h: True, 8),
        "roads": ways("roads", lambda h: h in ("trunk", "primary"), 12),
        "streets": ways("roads", lambda h: h == "secondary", 12),
        "traces": [ints(l.simplify(4).coords) for _, ml in traces(runs) for l in lines(ml.difference(hide))],
    }
    os.makedirs(out, exist_ok=True)
    json.dump(data, open(f"{out}/data.json", "w"), separators=(",", ":"), ensure_ascii=False)
    named = [p for p in parks if p["name"]]
    print(f"{len(runs)} runs to {runs[-1]['date']}; {sum(p['hit'] for p in named)} of {len(named)} named parks, "
          f"{sum(p['hit'] for p in parks) - sum(p['hit'] for p in named)} of {len(parks) - len(named)} unnamed; "
          f"{os.path.getsize(f'{out}/data.json') // 1024} KB")


if __name__ == "__main__":
    main(os.path.join(HERE, "..", "..", "assets", "parks2026"))
