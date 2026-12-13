# Sources — accessed 2026-12-04

Every centre in `data/centres.csv` traces to a source below. Nothing was
taken from memory, and no coordinate was estimated or centroided.

| # | Source | What was taken | Where it lives |
|---|---|---|---|
| 1 | **Department of Posts, OM No. 30-10/2022-D dated 05.12.2024**, "Processing of Speed Post and Registered articles at one hub", Mail Operations Division, Dak Bhawan, New Delhi — **Annexure-A (95 NSHs)** and **Annexure-B (163 ICHs)**, as reproduced in full at https://www.speedpost.report/2024/12/om-no-30-102022-d-processing-of-speed.html | The centre list itself: name, type (NSH/ICH) and postal circle for all **258 centres** | Copy of the page as fetched: `data/source/speedpost_report_OM_30-10-2022-D.html`; parsed programmatically by `build_centres.py` |
| 2 | **Lok Sabha Unstarred Question No. 1417, answered 10.02.2021** (Ministry of Communications, Dept of Posts), https://sansad.in/getFile/loksabhaquestions/annex/175/AU1417.pdf | Cross-check on scale and nomenclature: states Speed Post Centres were renamed NSH/ICH and gives 91 NSHs + 150 ICHs in 2021. The 2024 OM (source 1) is the later, revised network, hence 95 + 163 — the two documents are consistent with a network revision, and source 1 is the one used | Copy: `data/source/loksabha_AU1417_speed_post_centres.pdf` |
| 3 | **All India Pincode Directory** (Department of Posts / data.gov.in, 165,627 offices with latitude/longitude), fetched via its public GitHub mirror https://raw.githubusercontent.com/devzoy/indian-pincode/main/data/raw-data.csv.gz (the data.gov.in API timed out from this environment in the previous project; same route reused) | Each centre's **PIN and coordinates**: the centre city was matched to a real post office in the directory (head office preferred) and that office's PIN/lat/lon were used. The per-row `coord_basis` and `matched_office` columns in `data/centres.csv` say exactly which office supplied each centre's location | Downloaded fresh by `build_centres.py` on each run |

## Known source quirks (kept, not silently "fixed")

- The OM lists a few centres under a circle that is not their geographic
  state — e.g. NSH Panaji under Maharashtra circle (Goa is in Maharashtra
  postal circle — correct postal geography), NSH Port Blair under West
  Bengal circle, NSH Pathankot under Himachal Pradesh circle, ICH Kalka
  under Himachal Pradesh circle, NSH Trichy under Kerala circle and
  NSH Thrissur / NSH Tirupati under Tamil Nadu circle. The `circle`
  column reproduces the OM as printed; `state` is the geographic state
  from the Pincode Directory.
- The OM misspells some names ("NSH RURDURPUR" for Rudrapur, "KOZHIKKODE",
  "GHORAKHPUR"); `build_centres.py` documents each spelling alias it uses
  to match the directory. Centre names in `centres.csv` keep the OM
  spelling (title-cased).
- The Pincode Directory itself contains some erroneous fields — e.g. the
  row for Agartala H.O (799001) carries state/district "Telangana/Nirmal"
  while its PIN and coordinates are Agartala's. That one centre's state
  is corrected in `centres.csv` and the correction is noted in its
  `coord_basis`. Directory coordinates are used as published and were not
  independently surveyed.
