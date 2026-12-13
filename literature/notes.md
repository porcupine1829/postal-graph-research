# Literature & context notes

All sources below were consulted on 2026-12-04 via web search/publisher or
official pages. Numbering matches the References in RESEARCH_REPORT.md.

## Hub-and-spoke vs point-to-point — why the tree exists

- **Campbell & O'Kelly (2012)**, *Twenty-Five Years of Hub Location Research*,
  Transportation Science 46(2):153–169. DOI 10.1287/trsc.1120.0410.
  The canonical review, 25 years after O'Kelly's 1986 seminal papers.
  Hub networks exist because consolidating flows onto few trunk links
  exploits economies of scale: fewer links, fuller vehicles, sorting
  concentrated where volume justifies automation. The cost of that
  consolidation is circuity (detours) and hub delay — exactly the
  trade-off this project measures.
- **Alumur & Kara (2008)**, *Network hub location problems: The state of
  the art*, EJOR 190(1):1–21. DOI 10.1016/j.ejor.2007.06.008.
  Classification of hub location models (single/multiple allocation,
  capacitated/uncapacitated). Our tree = single-allocation hierarchy;
  hybrid = tree plus a small set of direct (non-hub) arcs, a structure
  the literature treats as a relaxation of pure single allocation.
- **Ernst & Krishnamoorthy (2010)**, *Hubbing and routing in postal
  delivery systems*, Annals of Operations Research 181:109–124.
  DOI 10.1007/s10479-010-0705-2. Directly on postal systems: hubbing in
  postal delivery is driven by sorting/consolidation economics; routing
  and hubbing decisions interact.
- **O'Kelly & Park (2023)**, *Contrasts in Sustainability between
  Hub-Based and Point-to-Point Airline Networks*, Sustainability
  15(20):15111. https://www.mdpi.com/2071-1050/15/20/15111
  Empirical distinction between hub networks (few high-betweenness
  nodes) and point-to-point networks (many moderate connections) across
  284 networks — a useful frame for our tree (hub) vs graph (mesh)
  extremes, with hybrid in between.
- **Hub-and-spoke network optimization with flow delay cost** (2024),
  Mathematics 12(10):1496. https://www.mdpi.com/2227-7390/12/10/1496
  Models exactly our tension: hub-and-spoke saves >14% total cost vs
  point-to-point in their China logistics case *despite* hub delay
  costs — consolidation economies are real, and hub delay is the price.
  Supports judging hybrid on both time AND cost (our RQ5).

## Shortest paths / routing method

- **Dijkstra (1959)**, *A note on two problems in connexion with
  graphs*, Numerische Mathematik 1:269–271. DOI 10.1007/BF01386390.
- **Dreyfus (1969)**, *An appraisal of some shortest-path algorithms*,
  Operations Research 17(3):395–412. Shows Dijkstra's algorithm extends
  to time-dependent networks under the FIFO property (leaving later
  cannot arrive earlier). Our model uses static edge weights plus a
  fixed hub entry cost — a FIFO-consistent simplification; true
  schedule-based (time-dependent) routing is future work.

## Statistics

- **Wilcoxon (1945)**, *Individual comparisons by ranking methods*,
  Biometrics Bulletin 1(6):80–83. Basis of the signed-rank test used
  for paired, skewed delivery-time differences.
- **Cliff (1993)**, *Dominance statistics: Ordinal analyses to answer
  ordinal questions*, Psychological Bulletin 114(3):494–509.
  DOI 10.1037/0033-2909.114.3.494. Cliff's delta, reported alongside
  the matched-pairs rank-biserial correlation.
- **Efron & Tibshirani (1993)**, *An Introduction to the Bootstrap*,
  Chapman & Hall. Percentile bootstrap CIs (5,000 resamples) used for
  mean/median paired differences.

## India-specific sources

- **Department of Posts, Citizens' Charter (2021)** — official service
  standards for Speed Post delivery: Local 1–2 days; Metro–Metro
  1–3 days; State Capital to State Capital 1–4 days; Same State
  1–4 days; Rest of the country 4–5 days (excluding day of posting,
  Sundays/holidays).
  https://indiapost.gov.in/documents/CitizenCharter2021.pdf
  → Used as an external sanity check on the model's tree times (§5.1
  of the report).
- **Department of Posts OM No. 30-10/2022-D (05.12.2024)** — the revised
  NSH/ICH network (95 NSH + 163 ICH) that defines our 258 centres.
  https://www.speedpost.report/2024/12/om-no-30-102022-d-processing-of-speed.html
  (official OM as reproduced; original PDF not reachable — see report §3.)
- **Lok Sabha Unstarred Question No. 7 (24.02.2016), "Sorting Hubs"** —
  official counts at the time: 94 NSH + 145 ICH.
  https://sansad.in/getFile/loksabhaquestions/annex/7/AU7.pdf?source=pqals
- **Mail Network Optimization Project (MNOP)** — Dept of Posts' own
  network redesign (PIB release): 89 sorting hubs created, bag-closing
  rationalised, POs mapped to hubs, explicitly to cut transit time via
  consolidation. Background for why India's network looks like a tree.
  https://taxguru.in/finance/department-posts-decides-revamp-mail-operations-line-international-best-practices.html
  (PIB release as reproduced.)
- **Department of Posts OM No. 30-37/2025-D (10.11.2025), Mail and
  Parcel Optimization Project (MPOP)** — 20 NSHs downgraded to ICHs
  based on mail profiles; crucially, the Department applies a
  **threshold of 50 articles/day** for continuing direct bag closing
  between hubs. This is a real-world, official analogue of our RQ3
  break-even analysis: direct links are kept only above a volume
  threshold. (OM as reproduced in a hosted PDF.)
  https://files.postofficerdcalculator.net/pdf/c6d444b1-10e6-4088-bae2-273455212509.pdf
