"""Build the Toronto parks map: every OSM park, coloured if a run went past or through it.

Usage: uv run --with requests --with shapely python _scripts/parks2026/build.py
Pulls new runs from Strava first (cached, see ../runs2026/build_data.py), then writes
assets/parks2026/data.json (parks only) and, outside this repo, a copy that also has the
run traces to ~/Documents/strava_sync/parks_private/data.json. OSM inputs are cached in ~/Documents/strava_sync/cache
(osm_parks.json, osm_toronto.json); delete those and re-download to refresh parks.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runs2026"))
from build_data import GTA, fetch_runs
from match import CACHE, load_parks, match, traces, xy
from shapely.geometry import LineString

PRIVATE = os.path.join(os.path.dirname(CACHE), "parks_private")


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


def main(out):
    runs = [r for r in fetch_runs() if in_gta(r)]
    city, parks = load_parks()
    match(runs, parks)
    near = city.buffer(1500)

    def ways(name, keep, eps):
        res = []
        for w in json.load(open(f"{CACHE}/osm_{name}.json"))["elements"]:
            g = w.get("geometry") or []
            if len(g) > 1 and keep(w.get("tags", {}).get("highway")):
                l = LineString([xy(p["lat"], p["lon"]) for p in g]).intersection(near)
                res += [ints(s.simplify(eps).coords) for s in lines(l)]
        return res

    # v = order of first visit (1 = first day, higher = more recent); no dates are written
    days = sorted({p["first"] for p in parks if p["hit"]})
    rank = {d: i + 1 for i, d in enumerate(days)}
    recs = []
    for p in sorted(parks, key=lambda p: -p["geom"].area):
        rings = [ints(r.coords) for q in polys(p["geom"].simplify(2)) for r in (q.exterior, *q.interiors)]
        rec = {"n": p["name"], "a": round(p["geom"].area / 1e4, 2), "p": rings}
        if p["hit"]:
            rec |= {"v": rank[p["first"]], "i": int(p["inside_m"] >= 20)}
        recs.append(rec)
    data = {
        "runs": len(runs), "parks": recs,
        "city": [ints(q.exterior.simplify(15).coords) for q in polys(city)],
        "lake": ways("lake", lambda h: True, 8),
        "roads": ways("roads", lambda h: h in ("trunk", "primary"), 12),
        "streets": ways("roads", lambda h: h == "secondary", 12),
    }
    # the public file never gets the traces; only the private copy does
    full = data | {"traces": [ints(s.simplify(4).coords) for _, ml in traces(runs) for s in ml.geoms]}
    for folder, d in ((out, data), (PRIVATE, full)):
        os.makedirs(folder, exist_ok=True)
        with open(f"{folder}/data.json", "w") as f:
            json.dump(d, f, separators=(",", ":"), ensure_ascii=False)
    named = [p for p in parks if p["name"]]
    print(f"{len(runs)} runs to {runs[-1]['date']}; {sum(p['hit'] for p in named)} of {len(named)} named parks, "
          f"{sum(p['hit'] for p in parks) - sum(p['hit'] for p in named)} of {len(parks) - len(named)} unnamed; "
          f"{os.path.getsize(f'{out}/data.json') // 1024} KB")


if __name__ == "__main__":
    main(os.path.join(HERE, "..", "..", "assets", "parks2026"))
