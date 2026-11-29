# Final (reconciled) extraction schema

One JSON object per included record, holding study-level fields and result rows. Produced by adjudicating the two
independent extractions against the source (deviation D4). Released with the paper as `data/extraction_final.csv`
(result rows) and `data/studies_final.csv` (study level), without quotes. The quotes stay in the local adjudication
files.

## Study level

record_id; first_author; year; basis (full_text / abstract); evidence_type (survey / export_evidence); state (one or
more); district_city; setting (farm, collection centre, retail/market, processing, mixed); sampling_start, sampling_end
(YYYY or YYYY-MM; null if not reported); sampling_period_assigned (P1 before Aug 2018, P2 Aug 2018-Mar 2025, P3 from
Apr 2025, or "unknown"; when the sampling date is not reported, use the period of the received/submission date and set
period_basis = "received_date", else "sampling_date"; if neither is known, use publication year minus 1 and set
period_basis = "publication_year_minus_1"); period_basis; related_records (same group or possibly overlapping samples,
for example R0033|R0037|R0070); quality Q1-Q7 (yes/no/unclear, reconciled); quality_notes; data_quality_flags (internal
inconsistencies as short codes plus text).

## Result rows

| Field | Rule |
|---|---|
| row_id | record_id + "-" + serial number |
| food_cat | milk / milk_product / meat / poultry_meat / eggs / fish / shrimp_prawn / honey |
| food_detail | for example raw pooled farm milk, pasteurised packet milk, broiler breast muscle |
| species | as reported (cattle, buffalo, goat, yak, chicken, Penaeus monodon, and so on) |
| subgroup | stratum (for example sea-caught vs farmed, raw vs pasteurised, district), or "all" |
| drug_inn | lowercase INN (sulfamethazine, not sulfadimidine; benzylpenicillin), or null for a class or "any" row |
| drug_class | tetracyclines / fluoroquinolones / quinolones / sulfonamides / diaminopyrimidines / beta-lactams / aminoglycosides / amphenicols / nitrofurans / nitroimidazoles / macrolides / polymyxins / any_antibiotic |
| level | drug / class / any (an "any antibiotic" overall row) |
| n_tested, n_positive, n_above_limit | numbers as reported; null if not reported |
| count_derived | true if summed from cells or computed from a percentage; derivation gives the arithmetic |
| positive_definition | above LOD / above kit cut-off / above limit, as stated |
| limit_value, limit_unit, limit_source | the limit the authors used (FSSAI / Codex / EU / JECFA / US FDA / kit / other) |
| conc_mean, conc_dispersion, conc_dispersion_type (SD/SE), conc_median, conc_min, conc_max, conc_unit, conc_basis | conc_basis = positives only / all samples / not stated |
| method_type | screening (microbial inhibition, ELISA, rapid kit, TLC, fluorimetry, receptor assay) or confirmatory (HPLC with any detector, LC-MS/MS, UPLC-MS/MS) |
| method_detail, lod, loq | as reported (text) |
| use_prevalence | true for the rows that enter pooled prevalence. False for subtotals that duplicate other rows, sequential-testing rows that re-test the same positives, post-intervention rows, and individual-animal rows after treatment |
| use_detection_pair | true if the row shows whether a specific drug or class was detected in a food (for the regulatory coverage measure); false for "any" rows |
| resolution | how a discrepancy between the two extractions was resolved, with the source location; "agreed" if none |
| location | page / table / figure |
