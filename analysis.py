#!/usr/bin/env python3
"""Postal Graph research analysis — reproduces every number in RESEARCH_REPORT.md.

Network: 258 REAL India Post NSH/ICH sorting centres (Dept of Posts OM
30-10/2022-D, 05.12.2024; PINs/coords from the All India Pincode Directory —
see data/centres.csv provenance columns and data/SOURCES_prior_project.md).

Systems (identical OD pairs, paired design):
  TREE   origin centre -> zone gateway NSH -> destination zone gateway -> dest
         centre; gateway entry costs HUB_COST_H (processing + dispatch wait).
  GRAPH  k=5 nearest-neighbour geographic mesh, Dijkstra on time (optimistic
         lower bound: no hub processing / dispatch waits).
  HYBRID tree backbone + cross-boundary shortcut edges (pairs <= radius km in
         different zone or circle), Dijkstra on the combined graph.

Analyses: validation, central run + paired statistics (Wilcoxon signed-rank,
rank-biserial, Cliff's delta, bootstrap CIs), sensitivity grid
(hub cost x line-haul speed x shortcut radius), seed stability, shortcut
ranking with attributed hours saved + break-even under stated cost
ASSUMPTIONS (labelled, not real India Post costs).

Dependencies: numpy, scipy, matplotlib only.
"""
import csv, gzip, heapq, json, math, random, sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).parent
DATA, RESULTS, FIGURES = ROOT / "data", ROOT / "results", ROOT / "figures"
for d in (RESULTS, FIGURES):
    d.mkdir(parents=True, exist_ok=True)

# ---------------- constants (central values = previous projects) -----------
DETOUR = 1.3
ROAD_KMH = 35.0            # mesh / shortcut speed (fixed, as in prior projects)
LEG_HANDLING_H = 0.5
LOCAL_LEG_H = 2.0          # fixed local leg at each end, all systems
MESH_K = 5
CENTRAL = dict(hub_cost=10.0, linehaul_kmh=45.0, radius=100.0)
N_PARCELS = 10_000
CENTRAL_SEED = 2026
BOOT_RESAMPLES = 5000
BOOT_SEED = 42

# Cost-model ASSUMPTIONS for break-even (NOT real India Post figures)
COST_PER_KM_INR = 30.0     # assumed all-in shuttle operating cost per km
ROUND_TRIPS_PER_DAY = 1    # one round trip per day per link
VALUE_PER_PARCEL_HOUR_INR = 10.0   # assumed value of one parcel-hour saved
VALUE_ALT_INR = 25.0               # alternative value, for sensitivity of break-even

GATEWAYS = {"1": "NSH New Delhi", "2": "NSH Lucknow", "3": "NSH Jaipur",
            "4": "NSH Mumbai", "5": "NSH Bengaluru", "6": "NSH Chennai",
            "7": "NSH Kolkata", "8": "NSH Patna"}

# ---------------- data ------------------------------------------------------
def load_centres():
    rows = list(csv.DictReader((DATA / "centres.csv").open()))
    for r in rows:
        r["lat"], r["lon"] = float(r["latitude"]), float(r["longitude"])
    return rows

CENTRES = load_centres()
N = len(CENTRES)
IDX = {c["name"]: i for i, c in enumerate(CENTRES)}
GW = {z: IDX[name] for z, name in GATEWAYS.items()}
GW_NODES = set(GW.values())

def hav(i, j):
    a, b = CENTRES[i], CENTRES[j]
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))

DIST = [[0.0] * N for _ in range(N)]
for i in range(N):
    for j in range(i + 1, N):
        DIST[i][j] = DIST[j][i] = hav(i, j)

def cross_boundary(i, j):
    return CENTRES[i]["zone"] != CENTRES[j]["zone"] or CENTRES[i]["circle"] != CENTRES[j]["circle"]

# census of close cross-boundary pairs at the central radius (fixed set)
CENSUS_PAIRS = [(i, j) for i in range(N) for j in range(i + 1, N)
                if cross_boundary(i, j) and DIST[i][j] <= CENTRAL["radius"]]

# ---------------- validation ------------------------------------------------
def validate():
    checks = {}
    checks["n_centres"] = N
    checks["duplicate_names"] = N - len({c["name"] for c in CENTRES})
    checks["duplicate_pins"] = N - len({c["pincode"] for c in CENTRES})
    checks["coords_in_india_bbox"] = all(6 <= c["lat"] <= 38 and 68 <= c["lon"] <= 98 for c in CENTRES)
    checks["zone_equals_pin_first_digit"] = all(c["zone"] == c["pincode"][0] for c in CENTRES)
    checks["zones_present"] = sorted({c["zone"] for c in CENTRES})
    # re-verify PINs (and matched office names) against the Pincode Directory
    pin_ok, name_ok = 0, 0
    directory_pins = set()
    office_at_pin = defaultdict(set)
    with gzip.open(DATA / "pincode_directory.csv.gz", "rt", encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            directory_pins.add(row["pincode"])
            office_at_pin[row["pincode"]].add(row["officename"].strip().lower())
    for c in CENTRES:
        if c["pincode"] in directory_pins:
            pin_ok += 1
            if c["matched_office"].strip().lower() in office_at_pin[c["pincode"]]:
                name_ok += 1
    checks["pins_found_in_pincode_directory"] = pin_ok
    checks["matched_office_name_found_at_pin"] = name_ok
    checks["directory_rows_pins"] = len(directory_pins)
    with (RESULTS / "validation.csv").open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["check", "value"])
        for k, v in checks.items():
            w.writerow([k, v])
    return checks

# ---------------- graphs ----------------------------------------------------
def build_backbone(linehaul_kmh):
    adj = defaultdict(list); pairs = set()
    def add(i, j):
        if i == j: return
        key = (min(i, j), max(i, j))
        if key in pairs: return
        pairs.add(key)
        km = DIST[i][j] * DETOUR; h = km / linehaul_kmh
        adj[i].append((j, h, km, "backbone")); adj[j].append((i, h, km, "backbone"))
    for i, c in enumerate(CENTRES):
        add(i, GW[c["zone"]])
    gws = sorted(GW_NODES)
    for a in range(len(gws)):
        for b in range(a + 1, len(gws)):
            add(gws[a], gws[b])
    return adj

def build_mesh():
    adj = defaultdict(list); pairs = set()
    def add(i, j):
        if i == j: return
        key = (min(i, j), max(i, j))
        if key in pairs: return
        pairs.add(key)
        km = DIST[i][j] * DETOUR; h = km / ROAD_KMH + LEG_HANDLING_H
        adj[i].append((j, h, km, "mesh")); adj[j].append((i, h, km, "mesh"))
    for i in range(N):
        near = sorted((j for j in range(N) if j != i), key=lambda j: DIST[i][j])
        for j in near[:MESH_K]: add(i, j)
    while True:  # join components
        seen, stack = {0}, [0]
        while stack:
            u = stack.pop()
            for v, *_ in adj[u]:
                if v not in seen: seen.add(v); stack.append(v)
        if len(seen) == N: break
        rest = [j for j in range(N) if j not in seen]
        i, j = min(((a, b) for a in seen for b in rest), key=lambda p: DIST[p[0]][p[1]])
        add(i, j)
    return adj

def shortcut_pairs(radius):
    return [(i, j) for i in range(N) for j in range(i + 1, N)
            if cross_boundary(i, j) and DIST[i][j] <= radius]

def build_hybrid(linehaul_kmh, radius):
    adj = build_backbone(linehaul_kmh)
    sc = shortcut_pairs(radius)
    for i, j in sc:
        km = DIST[i][j] * DETOUR; h = km / ROAD_KMH + LEG_HANDLING_H
        adj[i].append((j, h, km, "shortcut")); adj[j].append((i, h, km, "shortcut"))
    return adj, sc

def connected(adj):
    seen, stack = {0}, [0]
    while stack:
        u = stack.pop()
        for v, *_ in adj[u]:
            if v not in seen: seen.add(v); stack.append(v)
    return len(seen) == N

def dijkstra_path(adj, src, dst, hub_cost=0.0):
    """Earliest time src->dst; entering an intermediate gateway costs hub_cost.
    Returns (hours, km, hops, path_nodes, edge_kinds_used)."""
    dist = {src: 0.0}; prev = {}
    pq = [(0.0, src)]; seen = set()
    while pq:
        t, u = heapq.heappop(pq)
        if u in seen: continue
        seen.add(u)
        if u == dst: break
        for v, h, km, kind in adj[u]:
            extra = hub_cost if (v in GW_NODES and v not in (src, dst)) else 0.0
            nt = t + h + extra
            if v not in dist or nt < dist[v]:
                dist[v] = nt; prev[v] = (u, km, kind); heapq.heappush(pq, (nt, v))
    if dst not in dist: return (math.inf, math.inf, 0, [], [])
    path, kinds, km_tot = [dst], [], 0.0
    u = dst
    while u != src:
        u, km, kind = prev[u][0], prev[u][1], prev[u][2]
        km_tot += km; kinds.append(kind); path.append(u)
    path.reverse(); kinds.reverse()
    return (dist[dst], km_tot, len(path) - 1, path, kinds)

def tree_route(i, j, hub_cost, linehaul_kmh):
    if i == j: return (2 * LOCAL_LEG_H, 0.0, 0, [i])
    path = [i]
    for node in (GW[CENTRES[i]["zone"]], GW[CENTRES[j]["zone"]], j):
        if node != path[-1]: path.append(node)
    hours, km = 2 * LOCAL_LEG_H, 0.0
    for a, b in zip(path, path[1:]):
        leg = DIST[a][b] * DETOUR; km += leg; hours += leg / linehaul_kmh
    hours += hub_cost * (len(path) - 2)
    return hours, km, len(path) - 1, path

def run_pairs(pairs, hub_cost, linehaul_kmh, radius, mesh_adj, with_graph=True):
    hybrid_adj, _ = build_hybrid(linehaul_kmh, radius)
    out = []
    for i, j in pairs:
        th, tkm, thops, _ = tree_route(i, j, hub_cost, linehaul_kmh)
        hh, hkm, hhops, hpath, hkinds = dijkstra_path(hybrid_adj, i, j, hub_cost)
        hh += 2 * LOCAL_LEG_H
        if with_graph:
            gh, gkm, ghops, _, _ = dijkstra_path(mesh_adj, i, j)
            gh += 2 * LOCAL_LEG_H
        else:
            gh, gkm, ghops = float("nan"), float("nan"), 0
        out.append(dict(i=i, j=j, geo_km=DIST[i][j], tree_h=th, tree_km=tkm, tree_hops=thops,
                        graph_h=gh, graph_km=gkm, graph_hops=ghops,
                        hybrid_h=hh, hybrid_km=hkm, hybrid_hops=hhops,
                        hybrid_path=hpath, hybrid_kinds=hkinds))
    return out, hybrid_adj

def gen_pairs(n_parcels, seed):
    rng = random.Random(seed); pairs = []
    while len(pairs) < n_parcels:
        i, j = rng.randrange(N), rng.randrange(N)
        if i != j: pairs.append((i, j))
    return pairs

def summarise(rows):
    out = {}
    for s in ("tree", "graph", "hybrid"):
        hs = np.array([r[f"{s}_h"] for r in rows], dtype=float)
        hs = hs[np.isfinite(hs)]
        if hs.size == 0:
            out[s] = dict(mean_h=float("nan"), median_h=float("nan"), p90_h=float("nan"),
                          le24=float("nan"), le48=float("nan"), mean_km=float("nan"), mean_hops=float("nan"))
            continue
        out[s] = dict(mean_h=float(hs.mean()), median_h=float(np.median(hs)),
                      p90_h=float(np.percentile(hs, 90)),
                      le24=float(100 * (hs <= 24).mean()), le48=float(100 * (hs <= 48).mean()),
                      mean_km=float(np.mean([r[f"{s}_km"] for r in rows])),
                      mean_hops=float(np.mean([r[f"{s}_hops"] for r in rows])))
    return out

# ---------------- paired statistics ----------------------------------------
def cliffs_delta(x, y):
    """Cliff's delta between two distributions, O(n log n) via searchsorted."""
    xs, ys = np.sort(np.asarray(x, float)), np.sort(np.asarray(y, float))
    greater = np.sum(np.searchsorted(ys, xs, side="left"))          # pairs x>y
    less = np.sum(len(ys) - np.searchsorted(ys, xs, side="right"))  # pairs x<y
    return float((greater - less) / (len(xs) * len(ys)))

def paired_stats(rows, other):
    """Paired comparison tree vs `other` on rows; diffs = tree - other (h saved)."""
    tree = np.array([r["tree_h"] for r in rows], float)
    alt = np.array([r[f"{other}_h"] for r in rows], float)
    d = tree - alt
    n = len(d)
    nz = d[np.abs(d) > 1e-12]
    if len(nz) >= 10:
        w = stats.wilcoxon(d, zero_method="wilcox")
        p = float(w.pvalue)
        ranks = stats.rankdata(np.abs(nz))
        wpos, wneg = ranks[nz > 0].sum(), ranks[nz < 0].sum()
        rb = float((wpos - wneg) / (wpos + wneg)) if (wpos + wneg) > 0 else 0.0
    else:
        p, rb = float("nan"), float("nan")
    rng = np.random.default_rng(BOOT_SEED)
    means, meds = [], []
    for _ in range(BOOT_RESAMPLES):
        s = d[rng.integers(0, n, n)]
        means.append(s.mean()); meds.append(np.median(s))
    ci = lambda a: (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5)))
    mlo, mhi = ci(means); dlo, dhi = ci(meds)
    return dict(n=n, comparison=f"tree_vs_{other}", mean_diff_h=float(d.mean()),
                mean_diff_ci_lo=mlo, mean_diff_ci_hi=mhi,
                median_diff_h=float(np.median(d)), median_diff_ci_lo=dlo, median_diff_ci_hi=dhi,
                pct_mean_reduction=float(100 * d.mean() / tree.mean()),
                wilcoxon_p=p, rank_biserial=rb, cliffs_delta_tree_vs_other=cliffs_delta(tree, alt),
                share_parcels_improved=float(100 * (d > 1e-12).mean()),
                share_unchanged=float(100 * (np.abs(d) <= 1e-12).mean()))

def write_csv(path, rows, fields):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in fields})

# ---------------- main analyses ---------------------------------------------
def main():
    key = {}
    checks = validate(); key["validation"] = checks
    print("validation:", checks, flush=True)
    mesh = build_mesh()
    key["graph_connected_central"] = connected(mesh)

    # ---- central run (10,000 paired parcels, seed 2026)
    pairs = gen_pairs(N_PARCELS, CENTRAL_SEED)
    rows, hybrid_adj = run_pairs(pairs, CENTRAL["hub_cost"], CENTRAL["linehaul_kmh"],
                                 CENTRAL["radius"], mesh)
    census_rows, _ = run_pairs(CENSUS_PAIRS, CENTRAL["hub_cost"], CENTRAL["linehaul_kmh"],
                               CENTRAL["radius"], mesh)
    groups = {
        "overall_sample": rows,
        "cross_boundary_sample": [r for r in rows if r["geo_km"] <= 100 and cross_boundary(r["i"], r["j"])],
        "cross_boundary_census": census_rows,
        "longhaul_sample": [r for r in rows if r["geo_km"] > 1000],
        "intra_zone_sample": [r for r in rows if CENTRES[r["i"]]["zone"] == CENTRES[r["j"]]["zone"]],
    }
    key["group_sizes"] = {k: len(v) for k, v in groups.items()}
    key["central_summary"] = {k: summarise(v) for k, v in groups.items() if v}
    key["central_violations"] = int(sum(1 for r in rows if r["hybrid_h"] > r["tree_h"] + 1e-9))
    key["census_violations"] = int(sum(1 for r in census_rows if r["hybrid_h"] > r["tree_h"] + 1e-9))

    stats_rows = []
    for gname, grows in groups.items():
        if len(grows) < 10: continue
        for other in ("hybrid", "graph"):
            s = paired_stats(grows, other); s["group"] = gname; stats_rows.append(s)
    write_csv(RESULTS / "paired_stats.csv", stats_rows,
              ["group", "comparison", "n", "mean_diff_h", "mean_diff_ci_lo", "mean_diff_ci_hi",
               "median_diff_h", "median_diff_ci_lo", "median_diff_ci_hi", "pct_mean_reduction",
               "wilcoxon_p", "rank_biserial", "cliffs_delta_tree_vs_other",
               "share_parcels_improved", "share_unchanged"])
    key["paired_stats"] = stats_rows

    # parcels CSV for central run
    prow = []
    for r in rows:
        prow.append(dict(origin=CENTRES[r["i"]]["name"], destination=CENTRES[r["j"]]["name"],
                         geo_km=round(r["geo_km"], 1), tree_h=round(r["tree_h"], 2),
                         graph_h=round(r["graph_h"], 2), hybrid_h=round(r["hybrid_h"], 2),
                         tree_km=round(r["tree_km"]), graph_km=round(r["graph_km"]),
                         hybrid_km=round(r["hybrid_km"])))
    write_csv(RESULTS / "parcels_central.csv", prow,
              ["origin", "destination", "geo_km", "tree_h", "graph_h", "hybrid_h",
               "tree_km", "graph_km", "hybrid_km"])
    print("central done", flush=True)

    # ---- seed stability (tree+hybrid full; graph only for central seed)
    seed_rows = []
    for seed in (2026, 7, 123):
        spairs = gen_pairs(N_PARCELS, seed)
        srows, _ = run_pairs(spairs, CENTRAL["hub_cost"], CENTRAL["linehaul_kmh"],
                             CENTRAL["radius"], mesh, with_graph=(seed == 2026))
        s = summarise(srows)
        seed_rows.append(dict(seed=seed, tree_mean_h=round(s["tree"]["mean_h"], 2),
                              hybrid_mean_h=round(s["hybrid"]["mean_h"], 2),
                              graph_mean_h=round(s["graph"]["mean_h"], 2) if seed == 2026 else "",
                              hybrid_pct_reduction=round(100 * (s["tree"]["mean_h"] - s["hybrid"]["mean_h"]) / s["tree"]["mean_h"], 2),
                              violations=int(sum(1 for r in srows if r["hybrid_h"] > r["tree_h"] + 1e-9))))
    write_csv(RESULTS / "seed_stability.csv", seed_rows,
              ["seed", "tree_mean_h", "hybrid_mean_h", "graph_mean_h", "hybrid_pct_reduction", "violations"])
    key["seed_stability"] = seed_rows
    print("seeds done", flush=True)

    # ---- sensitivity grid: hub {0,5,10,20} x speed {35,45,60} x radius {50,75,100,150}
    grid_pairs = gen_pairs(3000, 999)
    grid_rows = []
    for hub in (0.0, 5.0, 10.0, 20.0):
        for speed in (35.0, 45.0, 60.0):
            for radius in (50.0, 75.0, 100.0, 150.0):
                grows, hadj = run_pairs(grid_pairs, hub, speed, radius, mesh, with_graph=False)
                crows, _ = run_pairs(CENSUS_PAIRS, hub, speed, radius, mesh, with_graph=False)
                gs, cs = summarise(grows), summarise(crows)
                grid_rows.append(dict(
                    hub_cost_h=hub, linehaul_kmh=speed, radius_km=radius,
                    n_shortcuts=len(shortcut_pairs(radius)),
                    census_tree_mean_h=round(cs["tree"]["mean_h"], 2),
                    census_hybrid_mean_h=round(cs["hybrid"]["mean_h"], 2),
                    census_pct_reduction=round(100 * (cs["tree"]["mean_h"] - cs["hybrid"]["mean_h"]) / cs["tree"]["mean_h"], 1),
                    overall_tree_mean_h=round(gs["tree"]["mean_h"], 2),
                    overall_hybrid_mean_h=round(gs["hybrid"]["mean_h"], 2),
                    overall_pct_reduction=round(100 * (gs["tree"]["mean_h"] - gs["hybrid"]["mean_h"]) / gs["tree"]["mean_h"], 1),
                    violations=int(sum(1 for r in grows + crows if r["hybrid_h"] > r["tree_h"] + 1e-9)),
                    hybrid_connected=connected(hadj)))
    write_csv(RESULTS / "sensitivity_grid.csv", grid_rows,
              ["hub_cost_h", "linehaul_kmh", "radius_km", "n_shortcuts", "census_tree_mean_h",
               "census_hybrid_mean_h", "census_pct_reduction", "overall_tree_mean_h",
               "overall_hybrid_mean_h", "overall_pct_reduction", "violations", "hybrid_connected"])
    key["sensitivity"] = grid_rows
    print("grid done", flush=True)

    do_all_pairs(mesh, key)      # shortcut ranking + break-even (RQ3)
    do_scale_economics(key)      # RQ5 — uses all-pairs flows saved by do_all_pairs
    make_figures(key)
    (RESULTS / "key_numbers.json").write_text(json.dumps(key, indent=1, default=str))
    print("ALL DONE", flush=True)

# ---------------- all-pairs census: shortcut ranking + flows ----------------
ALLPAIRS = {}   # filled by do_all_pairs, reused by scale economics
RANKING = []

def do_all_pairs(mesh, key):
    hub_cost, speed, radius = CENTRAL["hub_cost"], CENTRAL["linehaul_kmh"], CENTRAL["radius"]
    hybrid_adj, sc_pairs = build_hybrid(speed, radius)
    sc_set = {tuple(sorted(p)) for p in sc_pairs}
    link_flows = {s: defaultdict(float) for s in ("tree", "graph", "hybrid")}
    hub_flows = {s: defaultdict(float) for s in ("tree", "graph", "hybrid")}
    hours = {s: 0.0 for s in ("tree", "graph", "hybrid")}
    sc_use = defaultdict(float)      # directed pairs using the shortcut
    sc_saved = defaultdict(float)    # attributed hours saved (split if >1 shortcut used)
    total_pairs = 0
    for i in range(N):
        for j in range(N):
            if i == j: continue
            total_pairs += 1
            th, _, _, tpath = tree_route(i, j, hub_cost, speed)
            hh, _, _, hpath, hkinds = dijkstra_path(hybrid_adj, i, j, hub_cost)
            hh += 2 * LOCAL_LEG_H
            gh, _, _, gpath, _ = dijkstra_path(mesh, i, j)
            gh += 2 * LOCAL_LEG_H
            hours["tree"] += th; hours["hybrid"] += hh; hours["graph"] += gh
            for a, b in zip(tpath, tpath[1:]):
                link_flows["tree"][tuple(sorted((a, b)))] += 1
            for node in tpath[1:-1]: hub_flows["tree"][node] += 1
            for a, b in zip(gpath, gpath[1:]):
                link_flows["graph"][tuple(sorted((a, b)))] += 1
            for node in gpath[1:-1]: hub_flows["graph"][node] += 1
            used_sc = []
            for (a, b), kind in zip(zip(hpath, hpath[1:]), hkinds):
                link_flows["hybrid"][tuple(sorted((a, b)))] += 1
                if kind == "shortcut": used_sc.append(tuple(sorted((a, b))))
            for node in hpath[1:-1]: hub_flows["hybrid"][node] += 1
            if used_sc:
                saving = max(th - hh, 0.0)
                for e in used_sc:
                    sc_use[e] += 1
                    sc_saved[e] += saving / len(used_sc)
        if i % 50 == 0: print(f"all-pairs row {i}/{N}", flush=True)
    ALLPAIRS.update(link_flows=link_flows, hub_flows=hub_flows, total_pairs=total_pairs,
                    mean_hours={s: hours[s] / total_pairs for s in hours})
    total_saved = sum(sc_saved.values())
    ranked = sorted(sc_set, key=lambda e: -sc_saved.get(e, 0.0))
    cum = 0.0; pareto = {}
    for rank, e in enumerate(ranked, 1):
        cum += sc_saved.get(e, 0.0)
        if rank in (5, 10, 20): pareto[f"top{rank}_share_pct"] = round(100 * cum / total_saved, 1) if total_saved else 0.0
        a, b = e
        road_km = DIST[a][b] * DETOUR
        using = sc_use.get(e, 0.0); saved = sc_saved.get(e, 0.0)
        mean_saving = saved / using if using else 0.0
        daily_cost = ROUND_TRIPS_PER_DAY * 2 * road_km * COST_PER_KM_INR
        def breakeven(value):
            ben = mean_saving * value
            return round(daily_cost / ben, 1) if ben > 0 else float("inf")
        est_base = using * SCALE_BASELINE / total_pairs
        est_5x = using * SCALE_BASELINE * 5 / total_pairs
        be10 = breakeven(VALUE_PER_PARCEL_HOUR_INR)
        RANKING.append(dict(
            rank=rank, centre_a=CENTRES[a]["name"], city_a=CENTRES[a]["city"],
            centre_b=CENTRES[b]["name"], city_b=CENTRES[b]["city"],
            geo_km=round(DIST[a][b], 1), road_km=round(road_km, 1),
            directed_pairs_using=int(using), total_hours_saved_unit=round(saved, 1),
            mean_hours_saved_per_parcel=round(mean_saving, 2),
            share_of_total_saved_pct=round(100 * saved / total_saved, 2) if total_saved else 0.0,
            cum_share_pct=round(100 * cum / total_saved, 1) if total_saved else 0.0,
            daily_shuttle_cost_inr=round(daily_cost),
            breakeven_parcels_day_at_10inr=be10,
            breakeven_parcels_day_at_25inr=breakeven(VALUE_ALT_INR),
            est_parcels_day_baseline=round(est_base, 1), est_parcels_day_5x=round(est_5x, 1),
            clears_breakeven_baseline=("yes" if est_base >= be10 else "no"),
            clears_breakeven_5x=("yes" if est_5x >= be10 else "no")))
    write_csv(RESULTS / "shortcut_ranking.csv", RANKING,
              ["rank", "centre_a", "city_a", "centre_b", "city_b", "geo_km", "road_km",
               "directed_pairs_using", "total_hours_saved_unit", "mean_hours_saved_per_parcel",
               "share_of_total_saved_pct", "cum_share_pct", "daily_shuttle_cost_inr",
               "breakeven_parcels_day_at_10inr", "breakeven_parcels_day_at_25inr",
               "est_parcels_day_baseline", "est_parcels_day_5x",
               "clears_breakeven_baseline", "clears_breakeven_5x"])
    key["shortcut_pareto"] = pareto
    key["shortcut_total_hours_saved_unit"] = round(total_saved, 1)
    key["shortcuts_used_at_all"] = int(sum(1 for e in sc_set if sc_use.get(e, 0) > 0))
    key["shortcuts_total"] = len(sc_set)
    key["top15_shortcuts"] = RANKING[:15]
    key["n_clear_breakeven_baseline"] = int(sum(1 for r in RANKING if r["clears_breakeven_baseline"] == "yes"))
    key["n_clear_breakeven_5x"] = int(sum(1 for r in RANKING if r["clears_breakeven_5x"] == "yes"))
    key["allpairs_mean_hours"] = {k: round(v, 2) for k, v in ALLPAIRS["mean_hours"].items()}
    print("all-pairs done", flush=True)

# ---------------- RQ5: economies of scale -----------------------------------
SCALE_BASELINE = 50_000      # ASSUMPTION: baseline network volume, parcels/day
SCALE_FACTORS = (0.1, 0.5, 1.0, 5.0, 10.0)
CAP_PER_TRIP = 500           # ASSUMPTION: parcels per vehicle trip
VAR_COST_INR = 5.0           # ASSUMPTION: variable cost per parcel
SORT_TIERS = ((10_000, 5.0), (1_000, 8.0), (0, 12.0))  # ASSUMPTION: (min daily hub throughput, INR/parcel)

def sort_unit_cost(throughput_day):
    for lo, c in SORT_TIERS:
        if throughput_day >= lo: return c
    return SORT_TIERS[-1][1]

SCALE_ROWS = []
def do_scale_economics(key):
    P = ALLPAIRS["total_pairs"]
    central = key["central_summary"]["overall_sample"]
    for factor in SCALE_FACTORS:
        V = SCALE_BASELINE * factor
        for system in ("tree", "graph", "hybrid"):
            lf = ALLPAIRS["link_flows"][system]; hf = ALLPAIRS["hub_flows"][system]
            transport, utils, flows_day = 0.0, [], []
            for (a, b), unit_flow in lf.items():
                f = unit_flow * V / P
                if f <= 0: continue
                trips = math.ceil(f / CAP_PER_TRIP)
                transport += trips * (DIST[a][b] * DETOUR) * COST_PER_KM_INR
                utils.append(f / (trips * CAP_PER_TRIP)); flows_day.append(f)
            sorting = 0.0
            for h, unit_h in hf.items():
                t = unit_h * V / P
                sorting += t * sort_unit_cost(t)
            total = transport + sorting + VAR_COST_INR * V
            SCALE_ROWS.append(dict(
                volume_factor=factor, parcels_per_day=int(V), system=system,
                transport_cost_inr_day=round(transport), sorting_cost_inr_day=round(sorting),
                variable_cost_inr_day=round(VAR_COST_INR * V), total_cost_inr_day=round(total),
                cost_per_parcel_inr=round(total / V, 2),
                active_links=len(flows_day), median_link_parcels_day=round(float(np.median(flows_day)), 1),
                mean_link_utilisation=round(float(np.mean(utils)), 3),
                mean_delivery_h=round(central[system]["mean_h"], 1)))
    write_csv(RESULTS / "scale_economics.csv", SCALE_ROWS,
              ["volume_factor", "parcels_per_day", "system", "transport_cost_inr_day",
               "sorting_cost_inr_day", "variable_cost_inr_day", "total_cost_inr_day",
               "cost_per_parcel_inr", "active_links", "median_link_parcels_day",
               "mean_link_utilisation", "mean_delivery_h"])
    key["scale_economics"] = SCALE_ROWS
    print("scale economics done", flush=True)

# ---------------- figures -----------------------------------------------------
def make_figures(key):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    systems = ["tree", "graph", "hybrid"]; labels = ["Tree", "Graph", "Hybrid"]
    colors = ["#b03a2e", "#2874a6", "#1e8449"]
    s = key["central_summary"]["overall_sample"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, k, t in ((axes[0], "mean_h", "Mean delivery time (h)"), (axes[1], "p90_h", "p90 delivery time (h)")):
        ax.bar(labels, [s[x][k] for x in systems], color=colors); ax.set_title(t)
    fig.suptitle("Central run — all parcels (n=10,000 paired)")
    fig.tight_layout(); fig.savefig(FIGURES / "delivery_times.png", dpi=130); plt.close(fig)

    grid = key["sensitivity"]
    hubs = [0.0, 5.0, 10.0, 20.0]; radii = [50.0, 75.0, 100.0, 150.0]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    heat = np.array([[next(r["census_pct_reduction"] for r in grid
                            if r["hub_cost_h"] == h and r["radius_km"] == rad and r["linehaul_kmh"] == 45.0)
                      for rad in radii] for h in hubs])
    im = axes[0].imshow(heat, cmap="Greens", aspect="auto")
    axes[0].set_xticks(range(4), [f"{r:.0f}" for r in radii]); axes[0].set_yticks(range(4), [f"{h:.0f}" for h in hubs])
    axes[0].set_xlabel("shortcut radius (km)"); axes[0].set_ylabel("hub cost (h)")
    axes[0].set_title("Cross-boundary census: % time saved by hybrid (45 km/h)")
    for a in range(4):
        for b in range(4): axes[0].text(b, a, f"{heat[a][b]:.0f}%", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=axes[0], shrink=0.85)
    for rad in radii:
        ys = [next(r["overall_pct_reduction"] for r in grid
                   if r["hub_cost_h"] == h and r["radius_km"] == rad and r["linehaul_kmh"] == 45.0) for h in hubs]
        axes[1].plot(hubs, ys, marker="o", label=f"radius {rad:.0f} km")
    axes[1].set_xlabel("hub cost (h)"); axes[1].set_ylabel("% mean time saved (overall)")
    axes[1].set_title("Overall network: hybrid saving vs hub cost"); axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIGURES / "sensitivity.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    cum = [r["cum_share_pct"] for r in RANKING]; ax.plot(range(1, len(cum) + 1), cum, color="#1e8449")
    ax.axhline(50, color="grey", ls="--", lw=0.8); ax.set_xlabel("shortcuts ranked by hours saved")
    ax.set_ylabel("cumulative % of total hours saved"); ax.set_title("Pareto: hours saved by hybrid shortcuts (all-pairs census)")
    fig.tight_layout(); fig.savefig(FIGURES / "pareto_shortcuts.png", dpi=130); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    vols = sorted({r["parcels_per_day"] for r in SCALE_ROWS})
    for system, c in zip(systems, colors):
        ys = [next(r["cost_per_parcel_inr"] for r in SCALE_ROWS if r["system"] == system and r["parcels_per_day"] == v) for v in vols]
        axes[0].plot(vols, ys, marker="o", label=system.capitalize(), color=c)
        us = [next(r["mean_link_utilisation"] for r in SCALE_ROWS if r["system"] == system and r["parcels_per_day"] == v) for v in vols]
        axes[1].plot(vols, us, marker="o", label=system.capitalize(), color=c)
    axes[0].set_xscale("log"); axes[0].set_xlabel("network volume (parcels/day, log scale)")
    axes[0].set_ylabel("cost per parcel (INR, assumed costs)"); axes[0].set_title("Economies of scale: unit cost vs volume"); axes[0].legend()
    axes[1].set_xscale("log"); axes[1].set_xlabel("network volume (parcels/day, log scale)")
    axes[1].set_ylabel("mean link utilisation"); axes[1].set_title("Mean link utilisation vs volume"); axes[1].legend()
    fig.tight_layout(); fig.savefig(FIGURES / "scale_economics.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 8))
    top = {tuple(sorted((IDX[r["centre_a"]], IDX[r["centre_b"]]))) for r in RANKING[:15]}
    for r in RANKING:
        e = tuple(sorted((IDX[r["centre_a"]], IDX[r["centre_b"]])))
        a, b = e
        if e in top:
            ax.plot([CENTRES[a]["lon"], CENTRES[b]["lon"]], [CENTRES[a]["lat"], CENTRES[b]["lat"]], color="#b03a2e", lw=2.0, zorder=2)
        else:
            ax.plot([CENTRES[a]["lon"], CENTRES[b]["lon"]], [CENTRES[a]["lat"], CENTRES[b]["lat"]], color="#1e8449", lw=0.7, alpha=0.6, zorder=1)
    ax.scatter([c["lon"] for c in CENTRES], [c["lat"] for c in CENTRES], s=14, color="#2874a6", zorder=3)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.set_title("Hybrid shortcuts: top 15 by hours saved (red) vs rest (green)")
    fig.tight_layout(); fig.savefig(FIGURES / "map_shortcuts.png", dpi=130); plt.close(fig)
    print("figures done", flush=True)

if __name__ == "__main__":
    main()
