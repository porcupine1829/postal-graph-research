#!/usr/bin/env python3
"""Postal Graph Routing — interactive Streamlit app.

An app layer on top of the research project in this repository.  The routing
model below is a faithful re-implementation of ``analysis.py`` (same
constants, same gateway hierarchy, same Dijkstra formulation); the research
code, data and results are not modified by this file.

Deploy target: Posit Connect Cloud, from the repository root (app.py +
requirements.txt).  No secrets, API keys or external calls at runtime; every
input is a text file in this repo (data/centres.csv, results/*.csv,
results/key_numbers.json).
"""

import heapq
import json
import math
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent

# --------------------------------------------------------------------------
# Model constants — identical to analysis.py (central values)
# --------------------------------------------------------------------------
DETOUR = 1.3               # road km = straight-line km x 1.3
LINEHAUL_KMH = 45.0        # backbone (tree) speed
ROAD_KMH = 35.0            # mesh / shortcut speed
LEG_HANDLING_H = 0.5       # handling per mesh/shortcut leg
LOCAL_LEG_H = 2.0          # fixed local leg at each end, all systems
MESH_K = 5                 # graph mesh: 5 nearest neighbours
DEFAULT_HUB_COST_H = 10.0  # processing + dispatch wait per intermediate gateway
DEFAULT_RADIUS_KM = 100.0  # hybrid shortcut radius

GATEWAYS = {
    "1": "NSH New Delhi", "2": "NSH Lucknow", "3": "NSH Jaipur",
    "4": "NSH Mumbai", "5": "NSH Bengaluru", "6": "NSH Chennai",
    "7": "NSH Kolkata", "8": "NSH Patna",
}

SYSTEMS = ("tree", "graph", "hybrid")
LABELS = {"tree": "Tree (hierarchy)", "graph": "Graph (mesh)",
          "hybrid": "Hybrid (tree + shortcuts)"}
COLOURS = {"tree": "#e74c3c", "graph": "#4aa3df", "hybrid": "#2ecc71"}


# --------------------------------------------------------------------------
# Data loading (cached; text files only)
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_centres_df() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "centres.csv", dtype={"pincode": str, "zone": str})
    return df


@st.cache_data(show_spinner=False)
def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "results" / name)


@st.cache_data(show_spinner=False)
def load_key_numbers() -> dict:
    path = ROOT / "results" / "key_numbers.json"
    if path.exists():
        return json.loads(path.read_text())
    return {}


def centres_as_records(df: pd.DataFrame) -> list[dict]:
    records = df.to_dict("records")
    for r in records:
        r["lat"] = float(r["latitude"])
        r["lon"] = float(r["longitude"])
        r["zone"] = str(r["zone"])
    return records


# --------------------------------------------------------------------------
# Routing model — faithful to analysis.py
# --------------------------------------------------------------------------
def haversine_km(a: dict, b: dict) -> float:
    la1, lo1, la2, lo2 = map(
        math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 6371.0 * 2 * math.asin(math.sqrt(h))


@st.cache_resource(show_spinner=False)
def distance_matrix() -> np.ndarray:
    centres = centres_as_records(load_centres_df())
    n = len(centres)
    dist = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            dist[i, j] = dist[j, i] = haversine_km(centres[i], centres[j])
    return dist


def _gateway_indices(centres: list[dict]) -> dict[str, int]:
    idx = {c["name"]: i for i, c in enumerate(centres)}
    return {zone: idx[name] for zone, name in GATEWAYS.items()}


def cross_boundary(centres: list[dict], i: int, j: int) -> bool:
    return (centres[i]["zone"] != centres[j]["zone"]
            or centres[i]["circle"] != centres[j]["circle"])


def build_backbone(centres, dist):
    """Tree backbone edges: every centre to its zone gateway + gateway mesh."""
    gw = _gateway_indices(centres)
    adj = defaultdict(list)
    pairs = set()

    def add(i, j):
        if i == j:
            return
        key = (min(i, j), max(i, j))
        if key in pairs:
            return
        pairs.add(key)
        km = dist[i, j] * DETOUR
        h = km / LINEHAUL_KMH
        adj[i].append((j, h, km, "backbone"))
        adj[j].append((i, h, km, "backbone"))

    for i, c in enumerate(centres):
        add(i, gw[c["zone"]])
    gws = sorted(set(gw.values()))
    for a in range(len(gws)):
        for b in range(a + 1, len(gws)):
            add(gws[a], gws[b])
    return dict(adj)


def build_mesh(centres, dist):
    """Graph system: k-nearest-neighbour geographic mesh (components joined)."""
    n = len(centres)
    adj = defaultdict(list)
    pairs = set()

    def add(i, j):
        if i == j:
            return
        key = (min(i, j), max(i, j))
        if key in pairs:
            return
        pairs.add(key)
        km = dist[i, j] * DETOUR
        h = km / ROAD_KMH + LEG_HANDLING_H
        adj[i].append((j, h, km, "mesh"))
        adj[j].append((i, h, km, "mesh"))

    for i in range(n):
        near = np.argsort(dist[i])
        near = [int(j) for j in near if j != i][:MESH_K]
        for j in near:
            add(i, j)
    while True:  # join components, as in analysis.py
        seen, stack = {0}, [0]
        while stack:
            u = stack.pop()
            for v, *_ in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        if len(seen) == n:
            break
        rest = [j for j in range(n) if j not in seen]
        i, j = min(((a, b) for a in seen for b in rest),
                   key=lambda p: dist[p[0], p[1]])
        add(i, j)
    return dict(adj)


def shortcut_pairs(centres, dist, radius_km: float):
    n = len(centres)
    return [(i, j) for i in range(n) for j in range(i + 1, n)
            if cross_boundary(centres, i, j) and dist[i, j] <= radius_km]


def build_hybrid(centres, dist, radius_km: float):
    adj = {k: list(v) for k, v in build_backbone(centres, dist).items()}
    for i, j in shortcut_pairs(centres, dist, radius_km):
        km = dist[i, j] * DETOUR
        h = km / ROAD_KMH + LEG_HANDLING_H
        adj.setdefault(i, []).append((j, h, km, "shortcut"))
        adj.setdefault(j, []).append((i, h, km, "shortcut"))
    return adj


@st.cache_resource(show_spinner=False)
def get_graphs(radius_km: float):
    """Cached (backbone not needed separately, mesh, hybrid, n_shortcuts)."""
    centres = centres_as_records(load_centres_df())
    dist = distance_matrix()
    mesh = build_mesh(centres, dist)
    hybrid = build_hybrid(centres, dist, radius_km)
    return mesh, hybrid, len(shortcut_pairs(centres, dist, radius_km))


def dijkstra_path(adj, gateway_nodes, src, dst, hub_cost=0.0):
    """Earliest time src->dst; entering an intermediate gateway costs hub_cost.

    Returns (hours, routed_km, hops, path_nodes, edge_kinds).
    """
    dist_t = {src: 0.0}
    prev = {}
    pq = [(0.0, src)]
    seen = set()
    while pq:
        t, u = heapq.heappop(pq)
        if u in seen:
            continue
        seen.add(u)
        if u == dst:
            break
        for v, h, km, kind in adj.get(u, []):
            extra = hub_cost if (v in gateway_nodes and v not in (src, dst)) else 0.0
            nt = t + h + extra
            if v not in dist_t or nt < dist_t[v]:
                dist_t[v] = nt
                prev[v] = (u, km, kind)
                heapq.heappush(pq, (nt, v))
    if dst not in dist_t:
        return math.inf, math.inf, 0, [], []
    path, kinds, km_tot = [dst], [], 0.0
    u = dst
    while u != src:
        u, km, kind = prev[u]
        km_tot += km
        kinds.append(kind)
        path.append(u)
    path.reverse()
    kinds.reverse()
    return dist_t[dst], km_tot, len(path) - 1, path, kinds


def tree_route(centres, dist, i, j, hub_cost):
    if i == j:
        return 2 * LOCAL_LEG_H, 0.0, 0, [i]
    gw = _gateway_indices(centres)
    path = [i]
    for node in (gw[centres[i]["zone"]], gw[centres[j]["zone"]], j):
        if node != path[-1]:
            path.append(node)
    hours, km = 2 * LOCAL_LEG_H, 0.0
    for a, b in zip(path, path[1:]):
        leg = dist[a, b] * DETOUR
        km += leg
        hours += leg / LINEHAUL_KMH
    hours += hub_cost * (len(path) - 2)
    return hours, km, len(path) - 1, path


def compute_routes(centres, dist, mesh, hybrid, i, j, hub_cost):
    """Route one OD pair under all three systems. Returns dict by system."""
    gw_nodes = set(_gateway_indices(centres).values())
    th, tkm, thops, tpath = tree_route(centres, dist, i, j, hub_cost)
    gh, gkm, ghops, gpath, _ = dijkstra_path(mesh, gw_nodes, i, j, hub_cost=0.0)
    hh, hkm, hhops, hpath, hkinds = dijkstra_path(hybrid, gw_nodes, i, j, hub_cost)
    return {
        "tree": dict(hours=th, km=tkm, hops=thops, path=tpath, kinds=[]),
        "graph": dict(hours=gh + 2 * LOCAL_LEG_H, km=gkm, hops=ghops,
                      path=gpath, kinds=[]),
        "hybrid": dict(hours=hh + 2 * LOCAL_LEG_H, km=hkm, hops=hhops,
                       path=hpath, kinds=hkinds),
    }


def summarise(hours_by_system: dict[str, list[float]]) -> pd.DataFrame:
    rows = []
    for system in SYSTEMS:
        hs = np.asarray(hours_by_system[system], dtype=float)
        hs = hs[np.isfinite(hs)]
        if hs.size == 0:
            rows.append(dict(System=LABELS[system], n=0))
            continue
        rows.append(dict(
            System=LABELS[system], n=int(hs.size),
            **{"Mean (h)": round(float(hs.mean()), 1),
               "Median (h)": round(float(np.median(hs)), 1),
               "p90 (h)": round(float(np.percentile(hs, 90)), 1),
               "% ≤24h": round(float(100 * (hs <= 24).mean()), 1),
               "% ≤48h": round(float(100 * (hs <= 48).mean()), 1)}))
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def run_simulation(n_parcels: int, seed: int, hub_cost: float, radius_km: float):
    """Fresh paired simulation + fixed 75-pair cross-boundary census.

    Cached on (n, seed, hub_cost, radius), so re-renders are instant.
    """
    centres = centres_as_records(load_centres_df())
    dist = distance_matrix()
    mesh, hybrid, _ = get_graphs(radius_km)
    n = len(centres)

    rng = random.Random(seed)
    pairs = []
    while len(pairs) < n_parcels:
        i, j = rng.randrange(n), rng.randrange(n)
        if i != j:
            pairs.append((i, j))

    overall = {s: [] for s in SYSTEMS}
    sample_cross = {s: [] for s in SYSTEMS}
    for i, j in pairs:
        routes = compute_routes(centres, dist, mesh, hybrid, i, j, hub_cost)
        for s in SYSTEMS:
            overall[s].append(routes[s]["hours"])
        if dist[i, j] <= 100 and cross_boundary(centres, i, j):
            for s in SYSTEMS:
                sample_cross[s].append(routes[s]["hours"])

    # Fixed census definition from the research: all unordered pairs
    # ≤100 km apart in different zone/circle (75 pairs), whatever radius
    # the hybrid shortcuts currently use.
    census_pairs = shortcut_pairs(centres, dist, 100.0)
    census = {s: [] for s in SYSTEMS}
    for i, j in census_pairs:
        routes = compute_routes(centres, dist, mesh, hybrid, i, j, hub_cost)
        for s in SYSTEMS:
            census[s].append(routes[s]["hours"])

    return {
        "overall": summarise(overall),
        "sample_cross": summarise(sample_cross),
        "sample_cross_n": len(sample_cross["tree"]),
        "census": summarise(census),
        "census_n": len(census_pairs),
        "overall_means": {s: float(np.mean(overall[s])) for s in SYSTEMS},
    }


# --------------------------------------------------------------------------
# UI helpers
# --------------------------------------------------------------------------
def route_map(centres, routes, origin, destination):
    fig = go.Figure()
    fig.add_trace(go.Scattermapbox(
        lat=[c["lat"] for c in centres], lon=[c["lon"] for c in centres],
        mode="markers",
        marker=dict(size=4, color="#8a94a6", opacity=0.45),
        text=[f'{c["name"]} ({c["city"]}, zone {c["zone"]})' for c in centres],
        hoverinfo="text", name="All 258 centres", showlegend=True))
    for system in SYSTEMS:
        path = routes[system]["path"]
        fig.add_trace(go.Scattermapbox(
            lat=[centres[p]["lat"] for p in path],
            lon=[centres[p]["lon"] for p in path],
            mode="lines+markers",
            line=dict(width=3, color=COLOURS[system]),
            marker=dict(size=8, color=COLOURS[system]),
            text=[centres[p]["name"] for p in path],
            hoverinfo="text",
            name=f'{LABELS[system]} — {routes[system]["hours"]:.1f} h'))
    lats = [centres[p]["lat"] for s in SYSTEMS for p in routes[s]["path"]]
    lons = [centres[p]["lon"] for s in SYSTEMS for p in routes[s]["path"]]
    span = max(max(lats) - min(lats), max(lons) - min(lons), 0.5)
    zoom = float(np.clip(7.5 - math.log2(span), 3.2, 7.0))
    fig.update_layout(
        mapbox=dict(style="open-street-map",
                    center=dict(lat=float(np.mean(lats)), lon=float(np.mean(lons))),
                    zoom=zoom),
        margin=dict(l=0, r=0, t=0, b=0), height=520,
        legend=dict(bgcolor="rgba(20,24,32,0.85)", font=dict(color="#e8ecf3"),
                    x=0.01, y=0.99),
        paper_bgcolor="rgba(0,0,0,0)")
    return fig


def styled_chart(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=45, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color="#e8ecf3"),
                      legend=dict(bgcolor="rgba(0,0,0,0)"))
    return fig


# --------------------------------------------------------------------------
# App
# --------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="Postal Graph Routing — India Post Simulation",
                       page_icon="📮", layout="wide")
    st.markdown(
        """<style>
        .block-container {padding-top: 2.2rem; max-width: 1250px;}
        .finding {font-size: 1.18rem; line-height: 1.5;}
        </style>""", unsafe_allow_html=True)

    centres_df = load_centres_df()
    centres = centres_as_records(centres_df)
    dist = distance_matrix()
    names = [c["name"] for c in centres]
    name_to_idx = {name: i for i, name in enumerate(names)}

    st.title("📮 Postal Graph Routing")
    st.markdown("#### India Post Speed Post simulation — tree vs graph vs hybrid "
                "routing on the real 258-centre NSH/ICH network")
    st.markdown(
        '<p class="finding"><b>Headline finding:</b> for sorting centres that '
        'are geographically close but in different postal zones/circles, '
        'adding direct cross-boundary shortcuts to the existing hierarchy '
        '(<b>hybrid</b> routing) cuts mean delivery time from '
        '<b>44.5&nbsp;h to 7.0&nbsp;h</b> — while saving only 2.8% '
        'network-wide. The benefit is concentrated: the top 10 of 75 '
        'shortcuts deliver 62.1% of all hours saved.</p>',
        unsafe_allow_html=True)
    st.info(
        "**Honesty box — what is real vs modelled.** Centre identities, "
        "PINs and locations are real and verified (Dept of Posts OM "
        "30-10/2022-D; coordinates from the All India Pincode Directory). "
        "Schedules, speeds, hub waits and every rupee cost are **labelled "
        "modelling assumptions**, not India Post data. The tree's gateway "
        "hierarchy is a documented simplification (real NSHs also close "
        "direct bags, so the tree penalty is an upper bound), and pure "
        "**graph routing is an optimistic lower bound** — it assumes away "
        "dispatch schedules and hub processing.", icon="⚖️")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Real centres modelled", "258", "95 NSH + 163 ICH")
    k2.metric("Cross-boundary census", "44.5 h → 7.0 h", "tree → hybrid mean")
    k3.metric("Paired saving", "37.4 h", "95% CI 32.9–42.5")
    k4.metric("Network-wide saving", "2.8%", "hybrid vs tree")

    tab_route, tab_sim, tab_results, tab_about = st.tabs(
        ["🗺️ Route explorer", "🎲 Live simulation",
         "📊 Research results", "ℹ️ About & methods"])

    # ---------------- Route explorer ----------------
    with tab_route:
        st.subheader("Route explorer")
        st.caption(
            "Pick any two of the 258 real centres. Defaults are the "
            "top-ranked shortcut from the research (ICH Raigarh → ICH "
            "Jharsuguda, ~64 km apart but in different zones/circles).")
        c1, c2 = st.columns(2)
        origin_name = c1.selectbox(
            "Origin centre", names,
            index=name_to_idx.get("ICH Raigarh", 0))
        dest_name = c2.selectbox(
            "Destination centre", names,
            index=name_to_idx.get("ICH Jharsuguda", 1))
        s1, s2 = st.columns(2)
        hub_cost = s1.slider(
            "Hub processing + dispatch wait per intermediate gateway (h)",
            min_value=0.0, max_value=20.0, value=DEFAULT_HUB_COST_H, step=1.0,
            help="Central research value: 10 h. Sensitivity grid tested 0–20 h.")
        radius = s2.slider(
            "Hybrid shortcut radius (km)",
            min_value=25.0, max_value=200.0, value=DEFAULT_RADIUS_KM, step=5.0,
            help="Cross-boundary pairs at or below this straight-line "
                 "distance get a direct shortcut edge. Central value: 100 km; "
                 "the research found the effect needs radius ≥75 km.")

        mesh, hybrid, n_shortcuts = get_graphs(radius)
        i, j = name_to_idx[origin_name], name_to_idx[dest_name]
        routes = compute_routes(centres, dist, mesh, hybrid, i, j, hub_cost)
        geo_km = float(dist[i, j])
        boundary = ("different zone/circle — a cross-boundary pair"
                    if cross_boundary(centres, i, j)
                    else "same zone and circle")
        st.markdown(
            f"**{origin_name}** ({centres[i]['city']}, PIN {centres[i]['pincode']}, "
            f"zone {centres[i]['zone']}, {centres[i]['circle']} circle) → "
            f"**{dest_name}** ({centres[j]['city']}, PIN {centres[j]['pincode']}, "
            f"zone {centres[j]['zone']}, {centres[j]['circle']} circle) · "
            f"straight-line **{geo_km:.0f} km** · {boundary} · "
            f"hybrid graph currently has **{n_shortcuts}** shortcut edges "
            f"at radius {radius:.0f} km.")
        if i == j:
            st.warning("Origin and destination are the same centre — pick two "
                       "different centres to see routing differences.")

        cols = st.columns(3)
        for col, system in zip(cols, SYSTEMS):
            r = routes[system]
            col.metric(LABELS[system], f"{r['hours']:.1f} h",
                       f"{r['km']:.0f} routed km · {r['hops']} hops",
                       delta_color="off")
        saved = routes["tree"]["hours"] - routes["hybrid"]["hours"]
        if saved > 0.05:
            st.success(f"Hybrid saves **{saved:.1f} h** vs tree on this pair "
                       f"({100 * saved / routes['tree']['hours']:.0f}% faster).")
        else:
            st.caption("Hybrid does not improve on tree for this pair at the "
                       "current settings — most pairs gain nothing; the "
                       "benefit is concentrated on border pairs.")

        st.plotly_chart(route_map(centres, routes, i, j),
                        width="stretch")

        table = pd.DataFrame([{
            "System": LABELS[s],
            "Time (h)": round(routes[s]["hours"], 1),
            "Routed km": round(routes[s]["km"]),
            "Hops": routes[s]["hops"],
            "Path": " → ".join(centres[p]["name"] for p in routes[s]["path"]),
        } for s in SYSTEMS])
        st.dataframe(table, width="stretch", hide_index=True)
        st.caption(
            f"Model constants (identical to analysis.py): detour factor "
            f"{DETOUR}, backbone {LINEHAUL_KMH:.0f} km/h, road/mesh "
            f"{ROAD_KMH:.0f} km/h, {LEG_HANDLING_H} h handling per "
            f"mesh/shortcut leg, {LOCAL_LEG_H:.0f} h local leg at each end, "
            f"graph mesh k={MESH_K} nearest neighbours. Gateways: "
            + ", ".join(f"zone {z} {n}" for z, n in GATEWAYS.items()) + ".")

    # ---------------- Live simulation ----------------
    with tab_sim:
        st.subheader("Live paired simulation")
        st.caption(
            "Runs the same model fresh in your browser session: identical "
            "origin–destination pairs routed under all three systems "
            "(paired design), using the hub-cost and shortcut-radius "
            "settings from the Route explorer tab.")
        c1, c2, c3 = st.columns([2, 1, 1])
        n_parcels = c1.slider("Parcels", min_value=500, max_value=10_000,
                              value=2_000, step=500)
        seed = c2.number_input("Seed", value=2026, step=1)
        run = c3.button("▶ Run simulation", type="primary",
                        width="stretch")
        st.caption(f"Settings: hub cost {hub_cost:.0f} h · shortcut radius "
                   f"{radius:.0f} km · {n_parcels:,} parcels · seed {int(seed)}. "
                   "Results are cached per setting combination.")
        if run or "sim_result" not in st.session_state:
            with st.spinner("Routing parcels under all three systems…"):
                st.session_state["sim_result"] = run_simulation(
                    int(n_parcels), int(seed), float(hub_cost), float(radius))
                st.session_state["sim_settings"] = (
                    int(n_parcels), int(seed), float(hub_cost), float(radius))
        sim = st.session_state["sim_result"]
        used = st.session_state.get("sim_settings")
        if used != (int(n_parcels), int(seed), float(hub_cost), float(radius)):
            st.warning("Settings have changed since this run — press "
                       "**Run simulation** to refresh.")
        st.markdown("**All simulated parcels**")
        st.dataframe(sim["overall"], width="stretch", hide_index=True)
        means = sim["overall_means"]
        st.caption(
            f"Mean saving hybrid vs tree: "
            f"{means['tree'] - means['hybrid']:.2f} h "
            f"({100 * (means['tree'] - means['hybrid']) / means['tree']:.1f}%). "
            "In the full research run (10,000 parcels, central settings) "
            "this was 2.11 h / 2.8%.")
        st.markdown(
            f"**Close-but-cross-boundary census** — all {sim['census_n']} "
            "centre pairs ≤100 km apart in different zone/circle, routed "
            "live at the current settings (the research headline group)")
        st.dataframe(sim["census"], width="stretch", hide_index=True)
        st.markdown(
            f"**Close-but-cross-boundary pairs inside this sample** "
            f"(n={sim['sample_cross_n']} — small by chance under uniform "
            "demand, which is why the census above is the headline)")
        if sim["sample_cross_n"] > 0:
            st.dataframe(sim["sample_cross"], width="stretch",
                         hide_index=True)
        else:
            st.caption("No such pairs fell in this sample.")

    # ---------------- Research results ----------------
    with tab_results:
        st.subheader("Precomputed research results")
        st.caption("From the full study in this repo (10,000 paired parcels, "
                   "66,306-pair census, 48-scenario sensitivity grid). "
                   "Charts are drawn live from results/*.csv.")

        key = load_key_numbers()
        central = key.get("central_summary", {})
        if central:
            rows = []
            group_labels = {
                "overall_sample": "All parcels (n=10,000)",
                "cross_boundary_census": "Cross-boundary census (n=75)",
                "longhaul_sample": "Long-haul >1,000 km",
                "intra_zone_sample": "Intra-zone",
            }
            for group, label in group_labels.items():
                if group not in central:
                    continue
                row = {"Group": label}
                for s in SYSTEMS:
                    row[f"{LABELS[s]} mean (h)"] = round(
                        central[group][s]["mean_h"], 1)
                row["Tree %≤24h"] = round(central[group]["tree"]["le24"], 1)
                row["Hybrid %≤24h"] = round(central[group]["hybrid"]["le24"], 1)
                rows.append(row)
            st.markdown("**Central run by group**")
            st.dataframe(pd.DataFrame(rows), width="stretch",
                         hide_index=True)

        ranking = load_csv("shortcut_ranking.csv")
        st.markdown("**Top 10 cross-boundary shortcuts** (of 75; top 10 = "
                    "62.1% of all hours saved). Break-even volumes use "
                    "labelled cost assumptions — see About tab.")
        top10 = ranking.head(10).copy()
        top10["Link"] = top10["centre_a"] + " – " + top10["centre_b"]
        st.dataframe(
            top10[["rank", "Link", "geo_km", "mean_hours_saved_per_parcel",
                   "cum_share_pct", "breakeven_parcels_day_at_10inr",
                   "est_parcels_day_baseline", "clears_breakeven_baseline"]]
            .rename(columns={
                "rank": "#", "geo_km": "Geo km",
                "mean_hours_saved_per_parcel": "Mean saving (h/parcel)",
                "cum_share_pct": "Cumulative % of hours saved",
                "breakeven_parcels_day_at_10inr": "Break-even parcels/day",
                "est_parcels_day_baseline": "Est. parcels/day (baseline)",
                "clears_breakeven_baseline": "Clears break-even?"}),
            width="stretch", hide_index=True)
        fig = go.Figure(go.Bar(
            x=top10["cum_share_pct"], y=top10["Link"], orientation="h",
            marker_color=COLOURS["hybrid"],
            text=[f"{v:.1f}%" for v in top10["cum_share_pct"]],
            textposition="outside"))
        fig.update_layout(title="Cumulative share of hours saved — top 10 shortcuts",
                          xaxis_title="% of total hours saved",
                          yaxis=dict(autorange="reversed"))
        st.plotly_chart(styled_chart(fig, 420), width="stretch")

        scale = load_csv("scale_economics.csv")
        st.markdown("**Economies of scale** — hybrid's unit-cost premium "
                    "over tree (+3.8% at low volume) reverses to −1.8% at "
                    "10× volume as its few extra links fill up. All rupee "
                    "figures are labelled assumptions; only relative costs "
                    "are meaningful.")
        fig = go.Figure()
        for s in SYSTEMS:
            sub = scale[scale["system"] == s]
            fig.add_trace(go.Scatter(
                x=sub["parcels_per_day"], y=sub["cost_per_parcel_inr"],
                mode="lines+markers", name=LABELS[s],
                line=dict(color=COLOURS[s], width=3)))
        fig.update_layout(title="Cost per parcel vs network volume (assumed costs)",
                          xaxis=dict(title="Parcels/day (log scale)", type="log"),
                          yaxis_title="₹ per parcel")
        st.plotly_chart(styled_chart(fig), width="stretch")

        sens = load_csv("sensitivity_grid.csv")
        st.markdown("**Sensitivity** — cross-boundary time saving (%) by "
                    "hub cost and shortcut radius, at 45 km/h line-haul. "
                    "The ≥30% effect holds in every scenario with radius "
                    "≥75 km and fails only at 50 km, where most border "
                    "pairs never get connected.")
        sub = sens[sens["linehaul_kmh"] == 45.0]
        pivot = sub.pivot(index="hub_cost_h", columns="radius_km",
                          values="census_pct_reduction")
        fig = go.Figure(go.Heatmap(
            z=pivot.values, x=[f"{c:.0f} km" for c in pivot.columns],
            y=[f"{i:.0f} h" for i in pivot.index], colorscale="Greens",
            text=[[f"{v:.0f}%" for v in row] for row in pivot.values],
            texttemplate="%{text}", colorbar=dict(title="% saved")))
        fig.update_layout(title="Cross-boundary census: % time saved by hybrid",
                          xaxis_title="Shortcut radius",
                          yaxis_title="Hub cost")
        st.plotly_chart(styled_chart(fig), width="stretch")

    # ---------------- About ----------------
    with tab_about:
        st.subheader("About & methods")
        with st.expander("Data provenance — what is real", expanded=True):
            st.markdown(
                "- **258 centres** (95 National Sorting Hubs + 163 "
                "Intra-Circle Hubs): names, types and postal circles from "
                "Department of Posts **OM No. 30-10/2022-D dated "
                "05.12.2024**, Annexures A/B. The original PDF was not "
                "reachable from the research environment, so the list was "
                "taken from a verbatim reproduction of the OM and "
                "cross-checked for scale against a Lok Sabha answer.\n"
                "- **PINs and coordinates**: each centre matched to a real "
                "post office (head office preferred) in its city in the "
                "**All India Pincode Directory** (Dept of Posts / "
                "data.gov.in). All 258 PINs and matched office names were "
                "re-verified against the directory; provenance is recorded "
                "per row in `data/centres.csv`.\n"
                "- Coordinates are city-accurate (the head office's), not "
                "the sorting facility's surveyed location.")
        with st.expander("Methods in brief"):
            st.markdown(
                "- **Tree:** origin → origin-zone gateway NSH → "
                "destination-zone gateway → destination; entering an "
                "intermediate gateway costs the hub processing+wait time.\n"
                "- **Graph:** each centre linked to its 5 nearest "
                "neighbours; Dijkstra on time; no hub waits — an "
                "optimistic lower bound, not an implementable system.\n"
                "- **Hybrid:** tree backbone plus direct shortcut edges "
                "between cross-boundary pairs within the radius; Dijkstra "
                "on the combined graph. Hybrid can never be slower than "
                "tree (verified: 0 violations in every run).\n"
                "- Edge time = haversine km × 1.3 detour ÷ speed; "
                "mesh/shortcut legs add 0.5 h handling; a fixed 2 h local "
                "leg at each end applies to all systems.\n"
                "- Inference in the full study: paired Wilcoxon "
                "signed-rank tests, bootstrap 95% CIs, effect sizes, a "
                "48-scenario sensitivity grid, per-link break-even "
                "analysis and an economies-of-scale cost model.")
        with st.expander("Limitations — read before quoting a number"):
            st.markdown(
                "- Schedules, speeds, waits and **all rupee costs are "
                "modelling assumptions**, not India Post data. No real "
                "dispatch timetables, capacities or mail volumes were "
                "available or used.\n"
                "- The gateway hierarchy is a simplification: real NSHs "
                "also close direct bags to each other, so the measured "
                "tree penalty is an **upper bound** and candidate "
                "shortcuts must be checked against the actual "
                "bag-closing pattern.\n"
                "- Uniform origin–destination demand under-weights metro "
                "border pairs, so the shortcut *ranking* would shift "
                "under real volumes.\n"
                "- This is a simulation research project by Jinit Patel, "
                "not an India Post operational study.")
        st.markdown(
            "**Full report:** `RESEARCH_REPORT.md` in this repository "
            "(abstract, literature review, methods RQ1–RQ5, results, "
            "discussion, limitations, 15 verifiable references). "
            "`analysis.py` reproduces every number end-to-end.")
        st.caption("Built with Streamlit + Plotly. Map tiles © OpenStreetMap "
                   "contributors. No data leaves your session; all "
                   "computation runs from the text files in this repo.")


if __name__ == "__main__":
    main()
