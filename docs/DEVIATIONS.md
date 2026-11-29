# Deviations from the analysis plan (v1.0, frozen 29 November 2026, doi:10.5281/zenodo.24646273)

Each entry states what changed, why, when, and whether any result had been seen.

## D1. AI-assisted first-pass screening and OpenAlex enrichment (29 November 2026, during title/abstract screening; no residue result extracted)

The plan specifies one reviewer screening titles and abstracts, with a blind 20% re-screen for intra-rater agreement.
In practice: (1) every record was first given a proposed decision and reason by an AI-assisted pass using the plan's
eligibility criteria, after transparent keyword gates (antibiotic or veterinary drug term, residue term, food term;
Indian place or India-affiliated author); (2) because Crossref returns titles only, records were enriched by DOI with
OpenAlex abstracts and author institution countries (a screening aid, not an added search source); (3) the author
verifies all proposed includes, maybes and export-evidence records and a random 20% of proposed excludes (seed
20261129), and agreement between the AI-assisted pass and the author on that sample (Cohen's kappa) replaces the
planned intra-rater re-screen. Author decisions are recorded in `search/screening_title_abstract.csv`
(`author_decision`); no author decision is entered by the AI. The Methods will state the AI assistance.

## D2. Eligibility clarification: antibacterial agents (29 November 2026, during screening)

"Antibiotics or other antimicrobials" (plan section 3) is applied as antibacterial agents (including antibacterial
agents also used as growth promoters, and nitrofurans, nitroimidazoles and chloramphenicol). Studies that tested only
anthelmintics or other antiparasitic drugs are excluded; antiparasitic or other drugs tested alongside antibacterials
are extracted but reported separately, as the plan already does for non-antimicrobial veterinary drugs.
