# Cross-Boundary Shortcuts in a Hub-and-Spoke Postal Network: A Paired Simulation Study of Tree, Graph and Hybrid Routing on India's Real NSH/ICH Network

**Author:** Jinit Patel (analysis code and data: this repository)
**Date:** 4 December 2026
**Status:** Simulation research report. Centre identities and locations are real, sourced data; all schedules, speeds, waits and costs are modelled assumptions, labelled as such throughout. This is not an India Post operational study.

---

## Abstract

India Post routes Speed Post through a hub-and-spoke hierarchy keyed to the PIN code. That hierarchy is cost-efficient at scale — consolidation is *why* it exists — but it imposes a specific penalty: two centres that are geographically close yet sit in different postal zones or circles must exchange mail via distant gateway hubs. Using the complete, real network of 258 National Sorting Hubs (NSH) and Intra-Circle Hubs (ICH) from Department of Posts OM No. 30-10/2022-D (05.12.2024), with coordinates verified against the All India Pincode Directory, we simulate 10,000 paired parcels (plus a full census of all 66,306 directed centre pairs) under three routing systems: **tree** (gateway hierarchy), **graph** (geographic mesh, Dijkstra) and **hybrid** (tree + direct cross-boundary shortcuts ≤100 km). For close-but-cross-boundary pairs (census, n=75), hybrid reduces mean delivery time from 44.5 h to 7.0 h — a mean paired saving of 37.4 h (bootstrap 95% CI 32.9–42.5; Wilcoxon signed-rank p = 1.7×10⁻¹³; rank-biserial r = 1.00). The effect is robust: a ≥30% reduction holds in all 36 sensitivity scenarios with shortcut radius ≥75 km, and fails only when the radius (50 km) is too small to connect most border pairs. Network-wide, however, hybrid saves only 2.8% (H2 supported in 46 of 48 scenarios), and long-haul traffic gains ~1%. Benefit is highly concentrated: the top 10 of 75 shortcuts deliver 62.1% of all hours saved. Under an explicit, assumption-labelled cost model, 31 of 75 shortcuts clear their break-even volume at a 50,000 parcels/day baseline (50 of 75 at 5× volume), and hybrid's unit-cost premium over tree (+3.8% at low volume) disappears and reverses (−1.8%) at 10× volume. We recommend a pilot limited to the top-ranked, break-even-clearing cross-boundary links — which is, notably, the same threshold logic the Department of Posts itself applied in its 2025 Mail and Parcel Optimization Project (direct bags continued only above 50 articles/day).

---

## 1. Introduction & problem

A Speed Post article's route is decided by administrative topology, not geography. The PIN code's first digit assigns a zone, the first three a sorting district; mail climbs the hierarchy to a hub, crosses to the destination's side, and descends. For most origin–destination (OD) pairs this is sensible. For one class of pairs it is not: **places that are close on the map but on opposite sides of a zone or circle boundary** — Delhi–Ghaziabad, Panaji–Belagavi, Mangaluru–Kasaragod. Their mail detours through gateways that may be hundreds of kilometres away, paying a fixed processing-and-wait cost at each gateway, to travel a distance a road vehicle covers in two hours.

Two earlier prototype studies by the author framed the question. The first (sampled post offices, hubs placed at sample centroids) found a large border effect but exaggerated it. The second replaced centroids with the real 258-centre NSH/ICH network and found the effect survives in direction but shrinks ~20% in tree hours (subgroup tree mean 55.9 h → 44.5 h; hybrid 8.1 h → 7.0 h). This report turns that prototype into a research study: pre-stated hypotheses, paired inferential statistics with effect sizes and confidence intervals, a full sensitivity grid, per-link attribution with break-even analysis, and an explicit economies-of-scale cost model.

**Why the tree must be taken seriously.** Hub-and-spoke is not an accident or an inefficiency to be "fixed" by drawing straight lines. Consolidation produces real economies: a fixed vehicle trip cost spread over hundreds of parcels, high load factors on trunk routes, and sorting automation that is only viable at hub throughput levels [1, 2, 3]. India Post's own Mail Network Optimization Project redesigned Speed Post around exactly this logic — 89 sorting hubs, post offices mapped to hubs, bag-closing rationalised [11]. Any proposal to add direct links must therefore answer two questions, not one: *how much time does it save?* and *does the link carry enough volume to pay for itself?* The second question is the economies-of-scale question, and it is treated here as a first-class research question (RQ5), not a caveat.

## 2. Literature & context review

**Hub location and network design.** The hub location literature begins with O'Kelly's 1986 formulations and is surveyed in Campbell & O'Kelly (2012) [1] and Alumur & Kara (2008) [2]. Its central finding is the trade-off this report measures: consolidation on hub–hub links buys scale economies at the price of circuity and hub delay. Our "tree" is a single-allocation hierarchy in their taxonomy; our "hybrid" is that hierarchy relaxed by a small set of direct non-hub arcs. Ernst & Krishnamoorthy (2010) [3] treat hubbing and routing jointly for postal delivery systems specifically, noting that sorting/consolidation economics drive postal hubbing. O'Kelly & Park (2023) [4] empirically contrast hub networks (few high-betweenness nodes) with point-to-point networks across 284 airline networks — the two poles between which our hybrid sits. Most directly relevant, a 2024 hub-and-spoke optimisation study with explicit *flow delay costs* [5] finds hub-and-spoke beats point-to-point on total cost by >14% in a Chinese urban logistics case *despite* hub delays — evidence that the time-optimal and cost-optimal networks are genuinely different objects, which motivates RQ5.

**Routing method.** Shortest paths are computed with Dijkstra's algorithm [6]. Dreyfus (1969) [7] showed the algorithm extends to time-dependent networks under the FIFO property. Our model is a simplification of that setting: static edge travel times plus a fixed gateway entry cost (processing + average dispatch wait), which is FIFO-consistent but does not model real departure schedules. True schedule-based routing is identified as future work (§7).

**Statistical methods.** Delivery-time differences are paired and strongly right-skewed, so inference uses the Wilcoxon signed-rank test [8], the matched-pairs rank-biserial correlation, Cliff's delta [9] as a distributional effect size, and percentile bootstrap confidence intervals (5,000 resamples) following Efron & Tibshirani [10].

**India-specific context.** Three official sources anchor the model in reality:

1. **Published Speed Post transit standards.** The Department of Posts' Citizens' Charter [12] sets delivery standards for Speed Post: Local 1–2 days; Metro–Metro 1–3 days; State Capital to State Capital 1–4 days; Same State 1–4 days; Rest of the country 4–5 days (excluding the day of posting, Sundays and holidays). These are used in §5.1 as an external sanity check on the model's absolute times.
2. **The network itself.** OM No. 30-10/2022-D [13] defines the revised NSH/ICH network used here (95 NSH + 163 ICH); a 2016 Lok Sabha answer [14] gives the earlier scale (94 NSH + 145 ICH), consistent with a revised, slightly expanded network.
3. **Threshold-based direct linking is real Department practice.** The Mail and Parcel Optimization Project OM of 10.11.2025 [15] downgraded 20 NSHs on mail-profile analysis and directed that direct bag closing to a hub outside its circle continue where flow is **50 or more articles per day**. The Department, in other words, already operates the policy our RQ3 evaluates: direct links exist above a volume threshold and are withdrawn below it. Our break-even analysis is a simulation analogue of that rule, and §5.4 compares magnitudes.

## 3. Data

**What is real.** The 258 centres (95 NSH, 163 ICH), their names, types and postal circles are from Dept of Posts OM No. 30-10/2022-D dated 05.12.2024, Annexures A/B [13]. Each centre's PIN and coordinates are those of a real post office (head office preferred) in the centre's city, taken from the All India Pincode Directory (Dept of Posts / data.gov.in). Provenance is recorded per row in `data/centres.csv` (`matched_office`, `coord_basis`, `source` columns).

**Verification performed for this study** (`results/validation.csv`, reproduced by `analysis.py`): all 258 PINs are present in the Pincode Directory and the matched office name is found at that PIN in all 258 cases; no duplicate names or PINs; all coordinates lie within India's bounding box (lat 6–38, lon 68–98); the recorded zone equals the PIN's first digit for every centre; zones 1–8 are all present (zone 9, Army Postal Service, has no NSH/ICH in the OM).

**What is modelled, not real.** (i) The original OM PDF was not reachable on indiapost.gov.in from the research environment; the list was taken from a verbatim reproduction of the OM (copy preserved in the prior project's `data/source/`), cross-checked for scale against [14]. Transcription errors in that reproduction cannot be ruled out. (ii) Coordinates are city-accurate (the head office's), not the sorting facility's surveyed location. (iii) The gateway hierarchy (§4), all speeds, waits, and every cost figure are modelling assumptions. No real dispatch schedules, timetables, capacities or mail volumes were available or used.

## 4. Methods

### 4.1 Research questions and hypotheses (stated in advance)

| # | Question | Hypothesis |
|---|---|---|
| RQ1 | Does hybrid significantly reduce delivery time vs tree for close-but-cross-boundary pairs, with real centres? | **H1:** hybrid cuts cross-boundary mean time by ≥30% across the plausible parameter range |
| RQ2 | How sensitive is the effect to hub cost, line-haul speed and shortcut radius? | (addressed by the §4.5 grid; H1/H2 are re-tested in every cell) |
| RQ3 | Which specific links deliver the benefit, and at what volume does each break even? | **H3:** a minority of shortcuts account for the majority of hours saved (Pareto) |
| RQ4 | Where does hybrid *not* help? | **H2:** hybrid's overall-network mean saving is small (<10%) |
| RQ5 | How do unit costs compare as network volume scales, and when is hybrid cost-competitive? | **H4:** pure graph has the worst unit-cost economics at low/medium volume (flow fragmentation); hybrid's unit cost approaches tree's as volume grows, because its few extra links fill up |

### 4.2 Network models

Nodes: the 258 real centres. Gateways (tree backbone): the principal metro NSH of each PIN zone — 1 New Delhi, 2 Lucknow, 3 Jaipur, 4 Mumbai, 5 Bengaluru, 6 Chennai, 7 Kolkata, 8 Patna (a documented modelling choice, as in the prior project).

- **TREE:** origin → origin zone gateway → destination zone gateway → destination (coinciding levels skipped). Entering an intermediate gateway costs the hub cost (processing + dispatch wait).
- **GRAPH:** each centre linked to its 5 nearest neighbours (symmetrised, components joined); Dijkstra on time; no hub processing or waits — an **optimistic lower bound**, not an implementable system.
- **HYBRID:** tree backbone plus every cross-boundary shortcut edge (pair in different zone or circle, straight-line distance ≤ radius); Dijkstra on the combined graph with gateway entry costs. Hybrid can therefore never be slower than tree on any parcel; this is verified in every run (0 violations everywhere, §5).

Travel time on an edge = (haversine km × 1.3 detour factor) / speed; mesh/shortcut legs add 0.5 h handling. A fixed 2 h local leg at each end is charged to all systems equally.

### 4.3 Simulation design

Central run: 10,000 OD pairs drawn uniformly (seed 2026), identical pairs routed under all three systems (paired design). Subgroups: **cross-boundary census** — all 75 unordered centre pairs ≤100 km apart in different zone/circle (a census, not a sample; inference on it is interpreted as over a superpopulation of border configurations, §7); cross-boundary pairs within the sample (n=23); long-haul sample pairs (geo distance >1000 km, n=5,489); intra-zone sample pairs (n=1,287). Additionally, a **unit-demand census** of all 66,306 directed centre pairs is routed for link attribution (RQ3) and flow measurement (RQ5); each pair carries one parcel, so results scale linearly to any volume under the uniform-demand assumption.

### 4.4 Statistical methods

For each group and each comparison (tree–hybrid, tree–graph): paired differences d = tree − other (positive = hours saved). Wilcoxon signed-rank test (two-sided, zeros dropped); median and mean paired difference with percentile bootstrap 95% CIs (5,000 resamples, seed 42); matched-pairs rank-biserial correlation r = (W₊ − W₋)/(W₊ + W₋) over non-zero differences; Cliff's δ between the two systems' time distributions. Note that for tree–hybrid, d ≥ 0 by construction (hybrid ⊇ tree), so rank-biserial r = 1 whenever any difference is non-zero; the informative effect sizes there are the mean/median differences, their CIs, Cliff's δ and the share of parcels improved — all reported.

### 4.5 Sensitivity design

Full grid: hub cost {0, 5, 10, 20 h} × line-haul speed {35, 45, 60 km/h} × shortcut radius {50, 75, 100, 150 km} = 48 scenarios, each on a fixed 3,000-parcel sample (seed 999) plus the fixed 75-pair census (defined at ≤100 km regardless of scenario radius, so cells are comparable). Seed stability: the central run repeated with seeds 7 and 123.

### 4.6 Cost models — every figure an assumption

**Per-link break-even (RQ3).** A shortcut is served by one round trip per day. Daily cost = 2 × road km × ₹30/km. A parcel using the link benefits by its attributed hours saved × an assumed value of time of ₹10 per parcel-hour (₹25 in a sensitivity column). Break-even volume = daily cost ÷ benefit per parcel. Attributed saving: a parcel's total saving is split equally among the shortcut edges on its hybrid path. Estimated actual volume on a link at network volume V = (directed pairs using it ÷ 66,306) × V, under uniform demand.

**Scale-economics model (RQ5).** Parameters (all assumptions, chosen round and stated):

| Parameter | Value | Basis |
|---|---|---|
| Baseline network volume V₀ | 50,000 parcels/day | Assumption: the modelled centre-to-centre express stream on this 258-centre network |
| Volume scales | 0.1×, 0.5×, 1×, 5×, 10× V₀ | Design choice |
| Vehicle capacity | 500 parcels/trip | Assumption |
| Trip cost | ₹30 per road-km per trip | Assumption (same as RQ3) |
| Trips per link per day | ⌈link flow ÷ 500⌉ (step function) | Model rule |
| Variable cost | ₹5 per parcel | Assumption |
| Sorting cost per parcel handled at a hub | ₹12 if hub throughput <1,000/day; ₹8 if <10,000/day; ₹5 above | Assumption: 3-tier declining function of throughput |
| Link flows / hub throughputs | From the unit-demand census, scaled by V ÷ 66,306 | Measured in-model |

Delivery time in the scale model is taken from the central simulation and does not vary with volume (no congestion is modelled — a stated limitation, §7).

### 4.7 Central-run constants

| Constant | Value |
|---|---|
| Detour factor | 1.3 |
| Line-haul speed (backbone) | 45 km/h |
| Road speed (mesh/shortcuts) | 35 km/h |
| Hub cost (processing + wait) per intermediate gateway | 10 h |
| Handling per mesh/shortcut leg | 0.5 h |
| Local leg, each end | 2 h |
| Mesh degree | k = 5 |
| Shortcut radius (central) | 100 km |

## 5. Results

### 5.1 Central run and external sanity check (RQ1, RQ4)

| Group | n | Tree mean h | Graph mean h | Hybrid mean h | Tree %≤24h | Hybrid %≤24h |
|---|---|---|---|---|---|---|
| All parcels | 10,000 | 74.2 | 54.0 | 72.1 | 1.4 | 2.1 |
| Cross-boundary (sample) | 23 | 46.6 | 7.3 | 7.3 | 8.7 | 100 |
| **Cross-boundary (census)** | **75** | **44.5** | **7.1** | **7.0** | **12.0** | **100** |
| Long-haul >1000 km | 5,489 | 84.7 | 72.7 | 83.7 | 0.0 | 0.0 |
| Intra-zone | 1,287 | 37.7 | 23.2 | 36.9 | 10.6 | 12.8 |

*Sanity check against published standards [12]:* the Charter's Speed Post norm for "rest of the country" is 4–5 days (96–120 h) and for state-capital pairs 1–4 days. The model's tree mean of 74.2 h (≈3.1 days) for a uniform mix dominated by long inter-zone pairs sits inside the Charter's envelope; the cross-boundary census tree mean of 44.5 h (≈1.9 days) sits at the top of the Charter's *Local* norm (1–2 days) — precisely the anomaly under study: these pairs are geographically local but administratively non-local, and the hierarchy prices them accordingly. Hybrid's 7.0 h for those pairs is well inside the local norm. Model hours are continuous transit hours; Charter days exclude the posting day, Sundays and holidays, so the comparison is indicative, not exact.

*Note on comparability with the prior project:* tree figures reproduce the prior project exactly (74.2 h overall; 44.5 h census), validating the re-implementation. Graph figures differ slightly (54.0 vs 52.9 h overall; 7.1 vs 8.3 h census) because the prior project's mesh construction inadvertently skipped each node's single nearest neighbour; this study uses the true 5 nearest. Hybrid is unaffected (7.0 h in both).

### 5.2 Paired inference (RQ1, RQ4)

| Group / comparison | Mean saving h [95% CI] | Median saving h | Wilcoxon p | Rank-biserial | Cliff's δ | % parcels improved |
|---|---|---|---|---|---|---|
| Census (75) tree–hybrid | **37.4 [32.9, 42.5]** | 35.1 | 1.7×10⁻¹³ | 1.00 | 0.92 | 96.0 |
| Census (75) tree–graph | 37.4 [32.8, 42.5] | 35.1 | 6.7×10⁻¹⁴ | 1.00 | 0.92 | 96.0 |
| Sample cross-boundary (23) tree–hybrid | 39.2 [33.2, 46.0] | 39.3 | 2.4×10⁻⁷ | 1.00 | 1.00 | 100 |
| Overall (10,000) tree–hybrid | 2.11 [1.97, 2.26] | 0.0 | 1.1×10⁻²³⁹ | 1.00 | 0.05 | 13.8 |
| Overall (10,000) tree–graph | 20.2 [19.8, 20.6] | 18.0 | <0.001 | 0.86 | 0.46 | 84.5 |
| Long-haul (5,489) tree–hybrid | 0.97 [0.85, 1.09] | 0.0 | 6.7×10⁻¹⁰⁰ | 1.00 | 0.04 | 11.8 |
| Intra-zone (1,287) tree–hybrid | 0.77 [0.52, 1.05] | 0.0 | 3.5×10⁻⁸ | 1.00 | 0.03 | 2.9 |

Reading: **RQ1 is decisively supported at central parameters** — for cross-boundary pairs the saving is large (mean ≈37 h, ~84% reduction), tightly estimated, and near-universal (96–100% of pairs improve; the rest are unchanged, none worsen). **RQ4/H2's pattern is equally clear:** network-wide, hybrid's mean saving is 2.11 h (2.8%), the *median* parcel gains exactly 0 h, and only 13.8% of parcels improve at all — the benefit is real but confined to a minority of flows. Long-haul gains ~1 h (1.1%); intra-zone gains are negligible (Cliff's δ = 0.03). Pure graph's overall advantage (mean saving 20.2 h, δ = 0.46) is much broader — but it is a lower bound bought by assuming away dispatch schedules and hub processing (§7).

### 5.3 Sensitivity and seed stability (RQ2)

Across the 48-scenario grid (`results/sensitivity_grid.csv`, Figure `figures/sensitivity.png`):

- **H1 (≥30% census reduction) holds in 36 of 48 scenarios — and the split is exact:** it holds in **all 36 scenarios with shortcut radius ≥75 km** (reductions 48.2–89.2%, including every hub-cost-0 scenario, so the effect does not depend on the hub-cost assumption — gateway *detour distance* alone produces a ≥48% saving) and fails in **all 12 scenarios with radius 50 km** (13.6–17.4%), for an accounting reason: at 50 km only 16 of the 75 census pairs receive any shortcut, so the census mean is dominated by unconnected pairs. H1 is therefore supported *conditional on the shortcut radius being large enough to actually connect the border pairs (≥75 km in this network)* — a sharper and more useful statement than the original.
- **H2 (<10% overall saving) holds in 46 of 48 scenarios.** The two violations are the extreme corner (hub cost 20 h, radius 150 km, speeds 35/45 km/h), where overall saving reaches 10.3–11.2%. At central-adjacent settings the overall saving is 0.2–5%.
- Hybrid was never slower than tree in any scenario (0 violations across all grid runs), and the hybrid graph was connected in all 48.
- **Seed stability (central parameters):** tree mean 74.21 / 74.39 / 74.36 h and hybrid 72.10 / 72.30 / 72.37 h for seeds 2026 / 7 / 123 (hybrid reduction 2.84% / 2.80% / 2.67%) — sampling noise is immaterial to every headline claim.

### 5.4 Shortcut prioritisation and break-even (RQ3)

Attribution over the unit-demand census (66,306 directed pairs; total attributed saving 134,807 parcel-hours per unit-demand round):

- **H3 supported, precisely:** the top 5 of 75 shortcuts deliver **42.1%** of all hours saved, the top 10 deliver **62.1%**, the top 20 deliver **86.6%**. A minority of links (13%) accounts for the majority of the benefit. 72 of 75 shortcuts are used by at least one pair's optimal route.
- Top links are not the famous metro adjacencies; they are regional pairs whose gateways are exceptionally badly placed for them (e.g. Raigarh–Jharsuguda, Jhansi–Gwalior, Jagdalpur–Jeypore), each carrying through-traffic for ~440 directed pairs. Delhi–Ghaziabad ranks only 14th — its gateway is already in Delhi, so its detour is small.

**Top 15 shortcuts** (full table: `results/shortcut_ranking.csv`):

| # | Link | Geo km | Pairs using | Mean saving/parcel h | Break-even parcels/day (@₹10/h) | Est. parcels/day @ baseline | Clears? |
|---|---|---|---|---|---|---|---|
| 1 | ICH Raigarh – ICH Jharsuguda | 64.4 | 444 | 31.0 | 16.2 | 334.8 | yes |
| 2 | ICH Jhansi – NSH Gwalior | 90.8 | 440 | 31.1 | 22.8 | 331.8 | yes |
| 3 | ICH Jagdalpur – ICH Jeypore (K) | 62.1 | 450 | 27.3 | 17.7 | 339.3 | yes |
| 4 | ICH Nanded – ICH Nizamabad | 98.4 | 442 | 19.5 | 39.4 | 333.3 | yes |
| 5 | ICH Solapur – ICH Vijayapura | 94.9 | 438 | 19.3 | 38.3 | 330.3 | yes |
| 6 | NSH Panaji – NSH Belagavi | 82.6 | 434 | 19.3 | 33.3 | 327.3 | yes |
| 7 | NSH Agra – ICH Bharatpur | 51.3 | 430 | 11.2 | 35.8 | 324.3 | yes |
| 8 | NSH New Delhi – ICH Meerut | 64.0 | 720 | 6.6 | 76.1 | 542.9 | yes |
| 9 | NSH Mangaluru – ICH Kasaragod | 41.9 | 510 | 8.9 | 36.6 | 384.6 | yes |
| 10 | ICH Purulia – NSH Dhanbad | 52.1 | 442 | 10.1 | 40.3 | 333.3 | yes |
| 11 | ICH Asansol – NSH Jamshedpur | 81.8 | 694 | 6.2 | 103.4 | 523.3 | yes |
| 12 | ICH Malda – ICH Katihar | 83.8 | 442 | 11.3 | 57.6 | 279.0 | yes |
| 13 | NSH Karnal – NSH Saharanpur | 61.6 | 550 | 7.1 | 67.6 | 414.7 | yes |
| 14 | NSH New Delhi – NSH Ghaziabad | 22.3 | 306 | 11.6 | 15.0 | 230.7 | yes |
| 15 | ICH Raigarh – NSH Sambalpur | 77.2 | 94 | 35.0 | 17.2 | 70.9 | yes |

- **Break-even vs volume:** at the 50,000/day baseline, **31 of 75** shortcuts clear break-even (at the ₹10/parcel-hour value); at 5× volume, **50 of 75** clear. All top-15 clear at baseline, most by an order of magnitude, because a shortcut's traffic is mostly *through* traffic aggregated from hundreds of OD pairs — the link-level version of consolidation economies working in the shortcut's favour.
- **External reference point:** the break-evens of the top links (≈15–103 parcels/day) are the same order of magnitude as the Department of Posts' own MPOP threshold of 50 articles/day for continuing a direct bag [15]. Two very different routes — the Department's operational rule and this model's assumed costs — land on the same scale of answer, which raises confidence that the *form* of the recommendation (threshold-gated direct links) is realistic, even though the model's rupee figures are assumptions.

### 5.5 Economies of scale (RQ5)

Unit costs under the §4.6 model (assumed costs; only *relative* comparisons are meaningful). Delivery times are from §5.1 and are volume-invariant in this model.

| Volume (parcels/day) | Tree ₹/parcel | Graph ₹/parcel | Hybrid ₹/parcel | Hybrid vs tree |
|---|---|---|---|---|
| 5,000 (0.1×) | 1,063 | 845 | 1,104 | +3.8% |
| 25,000 (0.5×) | 280 | 282 | 291 | +3.9% |
| 50,000 (1×) | 186 | 218 | 191 | +2.9% |
| 250,000 (5×) | 159 | 158 | 157 | −1.0% |
| 500,000 (10×) | 158 | 148 | 155 | −1.8% |

Fragmentation and utilisation at baseline (1×): active links — tree 278, graph 760, hybrid 350. Median link flow — tree/hybrid 388 parcels/day, graph 222. Mean link utilisation — tree 0.78, graph 0.47, hybrid 0.64 (at 0.1× volume hybrid's utilisation is the lowest of all, 0.08: its extra links run nearly empty).

**H4 verdict — partially supported, in an instructive way.** The hybrid half of H4 is supported: hybrid's unit-cost premium over tree is small at low volume (+3.8%) and *shrinks monotonically with scale*, turning into a small advantage (−1.0% at 5×, −1.8% at 10×) because its 72 extra links fill up while the tree's cost floor is set by long gateway hauls. The graph half of H4 is **not** supported as stated: graph is not the most expensive system at low volume — it is the *cheapest* at 0.1× (₹845) and again at 10× (₹148), because its links are short and transport cost dominates there. Graph *is* the most expensive at the baseline 1× (₹218), but for the opposite reason to the one hypothesised: not transport fragmentation, but **sorting cost** — at 1×, graph's sorting bill is ₹34.6 lakh/day against tree's ₹5.2 lakh, because graph parcels are handled at ~8 intermediate nodes instead of ~3. Fragmentation is real (median link flow 43% below tree's; utilisation 0.47 vs 0.78), but in this cost model its penalty is non-monotonic and is outweighed at the extremes by graph's shorter hauls. The honest summary: **the time-optimal network (graph) and the cost-robust network (tree) genuinely conflict, and hybrid is the only system that is near-best on both criteria simultaneously at realistic volumes** — within ~3% of tree's unit cost at baseline while capturing essentially all of graph's cross-boundary time gain.

## 6. Discussion

**What the results mean operationally.** The hierarchy's border penalty is not primarily a distance problem; at radius ≥75 km the saving survives even with hub cost set to zero, and it grows with hub cost. It is a *topology* problem: two gateways' fixed costs and detour kilometres are charged to trips whose direct road time is 1–3 hours. A small, named set of direct links removes most of it. Because the benefit concentrates (top 10 links = 62%), a pilot does not need a network redesign — it needs roughly a dozen shuttle/bag arrangements, each of which the break-even analysis suggests is comfortably viable at plausible volumes, and each of which mirrors a mechanism (direct bag closing above a volume threshold) that India Post already operates and re-tuned as recently as the 2025 MPOP orders [15].

**Where time and cost conflict.** Pure graph routing is the time winner overall (54.0 h vs 74.2 h) and the mid-scale cost loser, and its time figures are in any case a lower bound: it assumes a parcel can always depart immediately on the geographically shortest chain of links, with no bag consolidation, no custody scans, no schedules. The scale model shows why no real operator runs it: 760 active links to staff, scan and schedule, the lowest load factors, and a sorting bill ~6.6× the tree's at baseline. Conversely the tree's cost efficiency is bought with the border penalty quantified in §5.2. Hybrid's proposition is precisely to buy back the worst of the time penalty at ~3% unit-cost premium at baseline, falling to zero premium as volume grows — and §5.4 shows the premium can be cut further by adopting only the top-N links rather than all 75 (the bottom 55 links contribute only ~13% of hours saved but all of their fixed trip costs; a top-20 hybrid is the natural cost-optimised variant, left as a quantified recommendation rather than a run experiment).

**Comparison with the earlier projects.** Against the centroid prototype, the effect shrank ~20% in tree hours — real gateways sit in metros, not at sample centroids, and charge the hub cost at most twice. Against the real-centre prototype, this study's central numbers confirm it (tree identical; hybrid identical) while adding what a prototype cannot say: the effect is statistically decisive (CI half-width ~5 h on a 37 h effect), robust across the plausible parameter grid except for too-small shortcut radii, stable across seeds, and economically gated in a way that matches the Department's own threshold practice.

**Recommendations.** (1) Pilot direct links for the top-ranked break-even-clearing pairs (§5.4), starting with Raigarh–Jharsuguda, Jhansi–Gwalior and Jagdalpur–Jeypore. (2) Gate every direct link on a measured volume threshold, reviewed as volumes grow — links that clear at 5× but not 1× volume are candidates for later phases, exactly as MPOP phases direct bags. (3) Set the connection radius by geography, not administration: in this network, shortcuts must reach ~75–100 km to connect the pairs that need them; a 50 km rule connects almost nothing. (4) Do not pursue pure mesh routing operationally; its role is as a benchmark lower bound.

## 7. Limitations

1. **Modelled schedules.** All speeds, waits and processing times are round constants. Real Speed Post uses air line-hauls on trunk routes (which would *reduce* tree long-haul times and *shrink* graph's overall advantage), departure cut-offs, and weekly holiday patterns. Conclusions are comparative across systems under identical constants, not predictions of real delivery times; the Charter comparison in §5.1 is a sanity check, not a calibration.
2. **Gateway hierarchy simplification.** Real NSHs also close direct bags to each other (that is, the real network is already partly hybrid). The tree here is therefore a stylised hierarchy; the measured "tree penalty" is an upper bound on the real system's border penalty, and the recommended links should be checked against the *actual* current bag-closing pattern before any operational use — some may already exist.
3. **Uniform OD demand.** Real mail volume is heavily metro-concentrated. Metro-adjacent border pairs (Delhi–Ghaziabad) are under-weighted here and regional pairs over-weighted relative to reality; the shortcut *ranking* would likely change under real volumes, though the census-level time effects (RQ1) do not depend on demand weights.
4. **Census inference.** The 75-pair census is the full population of qualifying centre pairs; its p-values and CIs are interpreted against a superpopulation of similar border configurations, not sampling error. The independent sample subgroup (n=23) corroborates the same effect size.
5. **City-level coordinates and source reproduction.** Coordinates are head-office locations in each centre's city, and the centre list comes from an official OM via a third-party reproduction (original PDF unreachable); both are documented in §3 and verified as far as the available sources allow.
6. **Cost model is illustrative.** Every rupee figure in §4.6/§5.4/§5.5 is an assumption chosen for transparency, not an India Post figure; absolute ₹/parcel values (which are high, because trunk trips are long and the assumed trip rate is uniform) should never be quoted — only relative comparisons and break-even *volumes* are meaningful. The scale model also omits congestion (times are volume-invariant), vehicle scheduling indivisibilities beyond the trip step function, and fixed facility costs.
7. **Graph is a bound, not a proposal** — it omits dispatch waits, custody/scanning and consolidation; both its times and its costs are optimistic in structure even where its totals come out higher.

## 8. Conclusions

With real centres, paired statistics and a full sensitivity grid, the border effect in India's postal hierarchy is real, large, localised and cheap to mitigate: hybrid routing saves a mean of 37.4 h (95% CI 32.9–42.5) on close-but-cross-boundary pairs, robustly across assumptions whenever shortcuts actually reach the pairs (radius ≥75 km), while changing almost nothing network-wide (2.8%) or for long-haul traffic (~1%). The benefit concentrates in a minority of links (top 10 of 75 = 62.1% of hours saved), most top links clear their break-even volumes by wide margins at plausible traffic levels, and hybrid's unit cost converges to — then slightly beats — the tree's as volume scales. The economies of scale that justify the tree are respected, not routed around: the correct recommendation is a threshold-gated, top-N hybrid — which is also, encouragingly, the direction the Department of Posts' own 2025 optimisation orders already point.

## References

1. Campbell, J.F. & O'Kelly, M.E. (2012). Twenty-Five Years of Hub Location Research. *Transportation Science* 46(2), 153–169. https://doi.org/10.1287/trsc.1120.0410
2. Alumur, S.A. & Kara, B.Y. (2008). Network hub location problems: The state of the art. *European Journal of Operational Research* 190(1), 1–21. https://doi.org/10.1016/j.ejor.2007.06.008
3. Ernst, A.T. & Krishnamoorthy, M. (2010). Hubbing and routing in postal delivery systems. *Annals of Operations Research* 181, 109–124. https://doi.org/10.1007/s10479-010-0705-2
4. O'Kelly, M.E. & Park, Y. (2023). Contrasts in Sustainability between Hub-Based and Point-to-Point Airline Networks. *Sustainability* 15(20), 15111. https://www.mdpi.com/2071-1050/15/20/15111
5. Hub-and-Spoke Network Optimization with Flow Delay Cost: The Case of Goods Delivery on Urban Logistics Networks in Eastern China (2024). *Mathematics* 12(10), 1496. https://www.mdpi.com/2227-7390/12/10/1496
6. Dijkstra, E.W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik* 1, 269–271. https://doi.org/10.1007/BF01386390
7. Dreyfus, S.E. (1969). An appraisal of some shortest-path algorithms. *Operations Research* 17(3), 395–412.
8. Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin* 1(6), 80–83.
9. Cliff, N. (1993). Dominance statistics: Ordinal analyses to answer ordinal questions. *Psychological Bulletin* 114(3), 494–509. https://doi.org/10.1037/0033-2909.114.3.494
10. Efron, B. & Tibshirani, R.J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
11. Department of Posts (2011). Mail Network Optimization Project — Consultative Committee / PIB release (as reproduced). https://taxguru.in/finance/department-posts-decides-revamp-mail-operations-line-international-best-practices.html
12. Department of Posts (2021). *Citizens' Charter of Department of Posts* — service standards for Speed Post (Local 1–2 days; Metro–Metro 1–3; State Capital to State Capital 1–4; Same State 1–4; Rest of the country 4–5). https://indiapost.gov.in/documents/CitizenCharter2021.pdf
13. Department of Posts (2024). OM No. 30-10/2022-D, 05.12.2024: Processing of Speed Post and Registered articles at one hub (revised NSH/ICH network, Annexures A/B) — as reproduced at https://www.speedpost.report/2024/12/om-no-30-102022-d-processing-of-speed.html
14. Lok Sabha (2016). Unstarred Question No. 7, answered 24.02.2016: Sorting Hubs (94 NSH, 145 ICH). https://sansad.in/getFile/loksabhaquestions/annex/7/AU7.pdf?source=pqals
15. Department of Posts (2025). OM No. 30-37/2025-D, 10.11.2025: Revised bag closing pattern for downgraded NSHs under the Mail and Parcel Optimization Project (MPOP) — direct bagging threshold of 50 articles/day (as reproduced in a hosted PDF). https://files.postofficerdcalculator.net/pdf/c6d444b1-10e6-4088-bae2-273455212509.pdf

*Reproduction:* `python3 analysis.py` regenerates every number, table and figure in this report from `data/centres.csv` (validation additionally uses `data/pincode_directory.csv.gz`). Literature notes: `literature/notes.md`.
