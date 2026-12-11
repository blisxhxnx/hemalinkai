# HemaLinkAI — Dataset Audit

## Real datasets USED
### UCI Blood Transfusion Service Center
- **Source:** https://archive.ics.uci.edu/dataset/176 (file `transfusion.data`).
- **Publisher / origin:** Yeh et al., *Expert Systems with Applications* 2009
  (DOI 10.1016/j.eswa.2008.07.018); Blood Transfusion Service Center, Hsin-Chu, Taiwan.
- **Download date:** 2026-12-11. **License:** UCI ML Repository terms (open for research;
  CC BY 4.0 per UCI's current repository policy — re-confirm on the dataset page).
- **Format:** CSV, 748 rows × 5 cols (Recency months, Frequency, Monetary cc, Time months,
  donated-in-March-2007). **Target rate:** 0.238 (class imbalance).
- **Missing values:** none. **Known biases:** single centre, one country, ~2007 vintage;
  RFM only; not thalassemia; not donor availability. **Permitted use:** research benchmark.
- **Relevance:** real donor-return benchmark for Module 2. **Limitation:** cannot represent
  patient transfusion needs or a live donor network — never presented as such.

## Real datasets INVESTIGATED but NOT used (with reason)
- **e-RaktKosh** (eraktkosh.mohfw.gov.in): public bank directories/availability; **no
  confirmed open API** for programmatic availability at record level → **mock adapter only**;
  not scraped; integration awaits authorisation.
- **PhysioNet / MIMIC-IV:** credentialed EHR; general hospital transfusions ≠ chronic
  thalassemia longitudinal patient–donor records → **not used** (avoid misrepresentation).
- **OpenStreetMap / admin boundaries:** could supply geography, but we use **synthetic
  coordinates** within macro-region boxes to avoid any real address exposure.

## Synthetic data (clearly labelled)
- Generator: `hemalink/data_generation/generator.py`; config `SynthConfig` (seeded).
- Default scale: 300 patients, 900 donors, 12 banks, ~2 years; ~1.1×10⁴ transfusions,
  ~1.4×10⁵ patient–donor contacts (~11% response rate).
- Injected realism: donor fatigue (30-day window), seasonality, rare-group scarcity,
  distance effects, non-response shocks, **latent collaborative affinity** (not an observable
  feature), ~25% missing Hb, abrupt interval changes.
- Every row carries `synthetic=True`. Provenance + counts in
  `data/synthetic/generation_config.json`.

## Integrity
Real (UCI) and synthetic data are **never merged** into one population. Synthetic results
are labelled synthetic throughout. No real patient/donor identities exist in the system.
