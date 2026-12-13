# Postal Graph — Research Project

A full research study (not a prototype) of tree vs graph vs hybrid routing on
India Post's **real** sorting network: the 258 NSH/ICH centres from Dept of
Posts OM No. 30-10/2022-D (05.12.2024), coordinates verified against the All
India Pincode Directory. Builds on `../postal-graph-simulation/` (centroid
prototype) and `../postal-graph-real-centres/` (real-centre prototype).

**Findings in one paragraph:** For centre pairs that are geographically close
but in different postal zones/circles, hybrid routing (tree + direct
cross-boundary shortcuts) cuts mean delivery time from 44.5 h to 7.0 h
(paired mean saving 37.4 h, 95% CI 32.9–42.5, Wilcoxon p = 1.7×10⁻¹³) —
robust across the sensitivity grid whenever the shortcut radius is ≥75 km —
while saving only 2.8% network-wide and ~1% on long-haul. The benefit is
concentrated: the top 10 of 75 shortcuts give 62.1% of all hours saved, 31 of
75 links clear their (assumption-labelled) break-even volume at a
50,000 parcels/day baseline, and hybrid's unit-cost premium over tree
(+3.8% at low volume) reverses to −1.8% at 10× volume in the
economies-of-scale model. Full paper: **RESEARCH_REPORT.md**.

## Live app

`app.py` is an interactive Streamlit app built on this research: a route
explorer over the 258 real centres (tree vs graph vs hybrid paths on a map,
with hub-cost and shortcut-radius sliders), a live paired simulation panel,
and a results dashboard drawn from `results/*.csv`. It reuses the exact
routing model and constants from `analysis.py` and needs only the text files
in this repo (no figures/PDF/source-data binaries).

Deployment is via **Posit Connect Cloud** from this repository (repo-root
`app.py` + `requirements.txt`, branch `main`) — the same platform as the
author's AI Auto-Analyst app. No live URL is listed here until deployment is
confirmed.

Run it locally:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run

```bash
python3 analysis.py    # ~1-2 minutes; regenerates all results + figures
```

Dependencies: Python 3, numpy, scipy, matplotlib. PDF: **RESEARCH_REPORT.pdf** (13 pp., all tables + 5 figures) — generated from the Markdown by `make_pdf.py` (reportlab; pandoc is not installed here, so run it with a venv that has reportlab installed).

## Contents

- `RESEARCH_REPORT.md` — the paper: abstract, literature review, data &
  provenance, methods (RQ1–RQ5, H1–H4, all constants), results by RQ,
  discussion (incl. economies of scale), limitations, conclusions, 15
  verifiable references. `RESEARCH_REPORT.pdf` is the same paper as a
  13-page PDF (all tables + 5 figures), built by `make_pdf.py`.
- `analysis.py` — reproduces every number/table/figure end-to-end.
- `data/centres.csv` — the 258 real centres with per-row provenance
  (copied from the real-centres project); `data/pincode_directory.csv.gz` —
  All India Pincode Directory used for PIN re-verification;
  `data/SOURCES_prior_project.md` — provenance notes from the source project.
- `results/` — `paired_stats.csv`, `sensitivity_grid.csv` (48 scenarios),
  `shortcut_ranking.csv` (all 75 links with break-evens), `scale_economics.csv`,
  `seed_stability.csv`, `parcels_central.csv`, `validation.csv`,
  `key_numbers.json`.
- `figures/` — delivery times, sensitivity heatmap/lines, shortcut Pareto
  curve, scale-economics curves, shortcut map.
- `literature/notes.md` — annotated literature & source notes.

## Honesty box

Centre identities/PINs/locations are real and verified. Schedules, speeds,
waits and **all rupee costs are labelled modelling assumptions**, not India
Post data. The tree's gateway hierarchy is a documented simplification (real
NSHs also close direct bags); graph routing is an optimistic lower bound.
See §7 of the report before quoting any number.
