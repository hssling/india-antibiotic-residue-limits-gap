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

**D1 outcome (29 November 2026).** The author verified 257 records (all 38 proposed candidates and 219 randomly sampled
proposed excludes). The author made each decision; on the author's instruction the decisions were typed into the
verification sheet with a spreadsheet tool. Agreement with the AI-assisted pass was 98.1% (Cohen's kappa 0.92 over
include/maybe/exclude). The author also excluded all 219 sampled excludes (one-sided 95% upper bound on the miss rate
1.4%, or at most about 12 eligible records among the 877 unverified excludes). Of the 15 proposed maybes, the author
included 3, kept 10 as maybe and excluded 2. The 2 export-evidence records were included and are analysed separately.
Result: 26 includes and 10 maybes go to full-text screening (`search/fulltext_set.csv`; statistics in
`search/screening_reliability.json`).

## D3. Records whose full text could not be obtained are assessed on the abstract (29 November 2026, before full-text screening; no residue result extracted)

The plan does not say how to handle unretrievable full texts. On the author's instruction, a candidate whose full text
cannot be obtained after open-access sources, author-supplied copies and a web search is screened and, if eligible,
extracted from its abstract (and from a linked thesis or report where one is openly available). Such records are flagged
(`fulltext_status = not_retrieved`). Their abstract-level counts (samples tested, positive, above limit) enter the
synthesis only where reported. They are counted in PRISMA as "reports not retrieved" and assessed on the abstract, and
a sensitivity analysis excludes them.

## D4. AI-assisted full-text screening and double extraction (29 November 2026, logged before any extracted result was seen)

The plan specifies one reviewer screening full texts and extracting every numeric value twice on separate occasions.
In practice: (1) an AI-assisted first pass proposes the full-text decision (exclusion codes E1-E7, applied in order,
`docs/FULLTEXT_SCREENING_GUIDE.md`), a reason with a verbatim quote, and a draft extraction in which every number carries
its verbatim supporting quote and location; (2) the author makes every full-text decision; (3) for included studies, a
second, independent AI-assisted extraction, blind to the first, is run and compared field by field by script, and
discrepancies are resolved against the source document; (4) the author checks every value in the final dataset against
the quoted source. Counts are never inferred; values derived from percentages are flagged. Agreement between the two
extractions (exact match by numeric field) is reported.

## D5. Period boundaries set from the official notification dates (29 November 2026, before any extracted result was analysed)

The plan's periods used approximate dates. They are now fixed from the texts in `regulatory/sources.csv`:
- P1 runs from 5 August 2011 to 19 July 2018. Within P1, the honey limits apply from 3 December 2014 (notification F. No. 1-12/Sci.Panel/(Notification)/FSSAI/2012).
- P2 runs from 20 July 2018 (notification No. 1-100/SP(PAR)-Notification/Enf/FSSAI/2014; the plan said 1 August 2018) to 31 March 2025.
- P3 runs from 1 April 2025 to 30 November 2026.
- P4 runs from 1 December 2026.

Two facts from the official texts that secondary summaries miss are also recorded. The 2018 prohibited list (2.3.2(2)) did not cover milk; milk was added in 2024. In P1, clause (2) prohibited use only in units processing seafood.

## D6. Citation searching by OpenAlex instead of hand-searching reference lists (29 November 2026, after full-text screening of database records)

The plan states that reference lists of included studies are hand-searched, with citing works checked through Crossref.
Instead, every work referenced by, or citing, the 27 included records was retrieved from OpenAlex, which gives a
complete listing that can be repeated (`src/11_citation_chasing.py`; 1,021 unique works). Works already in the
database pool were removed. The rest passed the same keyword gates (283 on topic), and records with any India signal
(author country, India or Indian, or an Indian State or city) received an AI-assisted proposal. The author verifies
all of those plus a seeded random 20% of the proposed excludes without an India signal (D1 procedure). The yield is
reported separately in the PRISMA diagram ("records identified from citation searching"). It is notable: the citation
search found Indian surveys, including two of honey, that the database searches missed. Many are in Indian journals
that PubMed and Europe PMC do not index, and the Discussion reports this as a limit on the sensitivity of the
database search.

## D7. Rules for reading the scope of FSSAI table entries (29 November 2026, before the gap measures were computed)

The plan classifies each drug x food x period as tolerance, prohibited or not listed, but does not say how to read the
regulation's scope phrases. They are applied literally (`src/13_regulatory_status.py`):
- "All edible animal tissues" covers meat, poultry meat, fish and shrimp/prawn, unless the entry says "except in
  fish". It does not cover milk, eggs or honey unless these are listed separately.
- Species headings decide the food category (cattle, buffalo, sheep, goat, pig → meat; chicken, poultry, turkey,
  duck, quail → poultry meat and eggs where listed; finfish, trout → fish; giant prawn → shrimp/prawn).
- A drug on a prohibited list for that food and period counts as prohibited, even where a tolerance row also exists.
- Class-level prohibitions (nitrofurans, nitroimidazoles, glycopeptides; in P1 also fluoroquinolones and most
  sulfonamides in seafood processing) apply to every member of the class.

A sensitivity analysis reads "all edible animal tissues" narrowly, as terrestrial meat only.
- (Added 29 November 2026, before results were interpreted.) The 2011 clause (2) prohibits use only "in any unit
  processing sea foods". Detections in P1 seafood sampled outside processing units are therefore classified
  separately, as "prohibited in processing units", not as prohibited.

## D8. Exploratory policy analyses (29 November 2026; rules fixed here before any of them was run)

These analyses go beyond the plan. They are reported as exploratory, are hypothesis-generating, and are not used to
reinterpret the planned estimates. The code is in `src/21_advanced.py`.

- **A1. Evidence-to-regulation responsiveness.** For each drug x food pair detected in samples taken before the 2024
  amendment, record its FSSAI status in each later period: closed by a tolerance limit, closed by a prohibition, still
  not listed, or coverage lost (a pair that had a limit and then became "not listed"). Reported as counts and a
  pair-level table.
- **A2. Benchmark dependence of compliance.** For detected rows that report a maximum concentration, convert units to
  ug/kg (ng/g = ppb = ug/kg; ug/g = ppm = mg/kg x 1000; ng/mL = ug/L, taken as ug/kg for milk and honey; ug/mL = mg/L
  x 1000). Compare the maximum with the FSSAI limit in force at sampling, the FSSAI limit in P3, the Codex MRL and the
  EU MRL. Report the share of detected pairs whose maximum exceeds each benchmark, and the pairs where the verdict
  depends on the benchmark. Rows flagged as implausible (ppm values in R0334) are excluded. This is a pair-level
  measure (does any sample exceed?), not a prevalence.
- **A3. Meta-regression of positivity.** Mixed-effects logit-proportion regression (Paule-Mandel tau-squared, Knapp-Hartung
  standard errors) on the study x food estimates. Moderators are entered one at a time (univariable): method
  (confirmatory vs screening), food (milk vs others), period (P1 vs P2+), setting (farm vs retail/market vs other),
  search arm (database vs citation/grey) and quality score (count of "yes" on Q1-Q7). One multivariable model with
  method, food and period is fitted only if at least 10 estimates per parameter are available.
- **A4. Testing panel vs detection yield, and domestic vs export.** For each drug, count the domestic studies that
  tested it and those that detected it (any food), with its WHO category and FSSAI status. Compare the drugs behind EU
  border notifications for Indian products (RASFF 2020-2026, EU audits) with the drugs tested in domestic surveys.
- **A5. Regulatory priority matrix.** For each detected drug x food pair, list three transparent components with no
  composite weighting: (i) WHO MIA 2024 category, (ii) current FSSAI status (P3/P4), (iii) breadth of evidence (number of
  studies detecting it and the pooled detection proportion where at least 2 studies exist). Pairs that are
  HPCIA/CIA, detected in at least 2 studies, and not listed or prohibited are tabulated as "priority for regulatory
  action". The matrix is shown in full so that readers can apply their own weights.
- **A6. Surveillance sample-size adequacy.** For the national FSSAI milk survey (G01) state rows, compute for each State
  the probability of detecting at least one non-compliant sample if the true prevalence were 1% (1 - 0.99^n), and the
  half-width of the 95% Clopper-Pearson interval for the observed proportion. Report the number of States sampled below
  n = 299 (the size needed to detect a 1% prevalence with 95% probability).

## D9. Class-level detections in the regulatory coverage measure (29 November 2026, found while checking A4; before any write-up)

The coverage measure counted only drug-level rows. One study (R0051) reports nitrofuran metabolites only as a class,
quantified at up to 40 ng/g in farmed prawns from Andhra Pradesh and Karnataka. Class-level detections now count as a
detected pair when every member of the class has the same FSSAI status for that food and period (nitrofurans,
nitroimidazoles). Only quantified detections count: positives, above-limit counts or concentrations. Mixed-status
classes (tetracyclines, sulfonamides, beta-lactams) are not counted at class level. Effect: 77 to 78 detected pairs,
plus one more prohibited-in-processing-units pair (P1). Testing counts in A4 include class-level rows.

## D10. Corrections after an independent methods review (29 November 2026; logged before the corrected analyses were run)

An independent reviewer, given only the code, the data and the official texts, found errors. These are corrected
below, and the headline figures will change. The pre-correction outputs are kept in git history.

1. **Periods.**
   - P1 is split into P1a (5 Aug 2011 – 2 Dec 2014) and P1b (3 Dec 2014 – 19 Jul 2018), because the honey limits apply only from 3 Dec 2014.
   - Samples taken before 5 Aug 2011 fall in P0. P0 predates the FSS (Contaminants, Toxins and Residues) Regulations, so these samples are not classified against FSSAI and are reported separately.
   - One rule applies to every study (`regulatory/study_periods.csv`):
     - Sampling dates set the period when they are reported.
     - Otherwise the received or submission date sets it, and the study is uncertain between two periods when that date falls within 12 months after a boundary.
     - Text evidence overrides the rule when the author has accepted it (R0006, R0321, G01).
     - Uncertain studies are evaluated in both periods. Only certain assignments enter the primary coverage measure.
2. **Lookup scope.**
   - "Except in fish" no longer re-adds fish, which was a regex error.
   - Cefquinome is now recognised.
   - In P3/P4 the 2024 text states that "the use of any antibiotic is not permitted during the honey production", so every antibacterial in honey is classified as prohibited, at the MRPL where one is listed.
   - The P3/P4 clause-(2) scope ("aquaculture and its products") is noted as not covering wild-caught seafood. No detected pair is affected.
3. **Detections.**
   - Class-level detections follow D9 as written: a class counts when every member shares one status. This is computed for every class, not a hard-coded list.
   - A drug the source names as detected without a count (G01: "oxytetracycline was the main antibiotic detected") counts through an explicit, quoted allow-list.
4. **Per-study estimates.**
   - A study's "all" row is used when one exists; subgroups are summed only when no such row exists.
   - Subgroups are keyed by row block, so labels shared between blocks no longer collide.
   - For tissue-level poultry data, one muscle tissue is used, so the same bird is not counted more than once.
5. **Pooling.**
   - Pooled estimates are reported only when at least three studies contribute; foods with fewer are described study by study.
   - Exceedance is pooled from confirmatory methods only, as the plan specifies. It is labelled "above the authors' benchmark" and stratified by whether that benchmark equals the FSSAI limit in force.
   - The two planned sensitivity analyses that were missing are added: the authors' benchmark against the FSSAI-matched benchmark, and low risk of bias only. Low risk of bias is defined as Q5 and Q6 "yes" plus Q1 or Q2 "yes".
   - The planned subgroups by setting and period are added.
   - A binomial generalised linear mixed model is added as a sensitivity analysis for extreme proportions.
6. **Data integrity.**
   - Every measure (coverage, prohibited detections, A1, A5) is also reported excluding R0334, which reports implausible ppm values and names a gas chromatograph as its HPLC, and R0271, which conflicts on its sample size.
   - Prohibited detections are reported with their study quality.
7. **Exploratory analyses.**
   - A1 looks up class pairs through a member drug.
   - Honey in 2024 is labelled "use prohibited; MRPL relaxed from 5 to 10 ug/kg", not "tightened".
   - A2 collapses to one pair per study x drug x food x period, using the maximum.
   - A3 codes setting at three levels and leaves uncertain periods out of the period moderator. Its multivariable model needs at least 10 estimates per parameter, intercept included. Knapp-Hartung is stated as truncated at 1.
   - A5 uses each study's prevalence rows (numerator and denominator from the same row), leaves out sequential re-test rows, and counts related records as one evidence source.
8. **Reporting.** Coverage is reported as shares of distinct drug x food pairs and of studies, as well as of study-pairs.

## D11. Second verification round (29 November 2026; logged before the corrected analyses were run)

A second independent reviewer checked the D10 fixes. The remaining problems are corrected as follows:

1. **GLMM sensitivity analysis.** It is estimated by MAP/Laplace (`fit_map`) instead of variational Bayes, whose intervals were far too narrow.
2. **A5.**
   - Pooled detection uses one estimate per study, selected as in the main analysis (all-sample row, blocks, one muscle tissue).
   - Related records (taken from the `related_records` field) contribute their largest study only.
   - Pooling needs at least 3 studies.
3. **Subgroups.**
   - Pooling needs at least 3 studies.
   - A setting described as "not reported" is classed as mixed/other before any other keyword is tested.
4. **FSSAI-benchmark stratum.** A study counts only if every contributing exceedance row names FSSAI as its sole benchmark, the study's period is certain, and that period had an FSSAI limit for each drug-food row. Multi-source benchmarks are excluded.
5. **A1 labels.**
   - Class pairs whose members differ in status in a period are labelled "mixed".
   - Honey labels state each drug's own limit change.
   - A branch is added for pairs that moved from the processing-unit ban to a tolerance limit.
6. **G01.** The author's P2 assignment stands. A sensitivity analysis places G01 in P1b.
7. **Period rule.**
   - C0366 (received 39 days after 5 Aug 2011) is P0 by the same reasoning as R0321: sampling, analysis and writing cannot fit in 39 days. Its abstract dates sampling to about 2006-07.
   - The publication-year fallback (publication year minus 1, used when neither sampling nor received date is available) is stated as part of the rule.
8. **C0366 estimate.** The P. monodon block of C0366, which reports one drug only, is not used as a denominator for any-antibiotic positivity. C0412 keeps the author-approved drug-row estimate (round-2 decision 3).
9. **Housekeeping.** The A2 row count is renamed `rows_all`.

## D12. Post hoc descriptive analysis of analytical methods, A7 (4 December 2026; added after all results were seen)

After *Food Control* declined the manuscript without review, it was retargeted to the *Journal of Food Science and
Technology*, whose readers are food analysts. A descriptive analysis of the analytical methods used by the 43 domestic
surveys was added. It was specified after every other result had been seen, it is labelled post hoc wherever reported,
and it changes no earlier estimate.

Rules (fixed before the script was run):
1. Each extracted result row is assigned one or more technique families from the extracted `method_detail` text:
   LC-MS/MS (any tandem or single mass-spectrometric method); HPLC with UV, diode-array, photodiode-array or
   fluorescence detection; rapid kits and immunoassays (ELISA, receptor and lateral-flow kits, immunogold assays);
   microbial inhibition tests (agar diffusion, spore-based and commercial inhibition kits); other chemical tests (TLC,
   fluorimetry); method not described.
2. A survey uses a family if any of its result rows does. A survey is "confirmatory" if any row has
   `method_type = confirmatory` (the existing extraction field), otherwise "screening only".
3. Method validation and handling of results below the limit of quantification are taken from the existing quality
   ratings Q6 and Q7 (yes / no / unclear).
4. Outputs: `data_local/outputs/methods_by_study.csv`, `methods_summary.csv`, `methods_summary.json`
   (src/24_methods.py). Every survey must receive at least one family; the script stops otherwise.

## D13. Corrections after the independent review of 5 December 2026 (logged before any rerun)

An independent file-only review of the v1.1.0 package raised the following; each was checked against the source files
before being accepted.
1. **EU comparator for ciprofloxacin.** The EU MRL for enrofloxacin (Regulation (EU) No 37/2010) has the marker residue
   "sum of enrofloxacin and ciprofloxacin". `src/16_comparators.py` attached it to enrofloxacin only, so ciprofloxacin
   was labelled "not authorised". From v1.1.1 a substance named in another substance's sum marker residue takes that
   MRL for the same species and tissue (flagged `eu_via_marker`). No FSSAI status changes.
2. **Fig. 1 quinolone rows.** Danofloxacin, flumequine and oxolinic acid hold Indian tolerance limits in
   `regulatory/fssai_status_lookup.csv` but were not drawn in the regulatory map; they are added. The map's data and
   every count are unchanged.
3. **WHO category in A4.** Drugs absent from `regulatory/who_mia_map.csv` (sulfadoxine) take the category of their
   class (as `src/14_analysis.py` already did), instead of a blank cell.
4. **GLMM wording.** The A5 GLMM sensitivity is a posterior mode with a Laplace-approximate 95% interval (`fit_map`);
   the docstring that called it a variational posterior mean is corrected. No number changes.
5. **GLMM reproducibility.** The MAP optimiser returns values that differ between runs in the sixth decimal place, so
   the GLMM estimates are written rounded to four decimals (reported values, to one decimal of a percentage, unchanged).
6. **Class status in A5.** A5 took the current status of a class-level pair from its first member drug, whereas A1
   applies the D11.5 rule (a class status only when every member has it, otherwise 'mixed'). A5 now uses the A1 rule,
   so tetracyclines (class) in milk is 'mixed' in both tables. No priority flag changes (the class is HIA).

## D14. Post hoc sensitivity analyses of the regulatory-coverage measure (5 December 2026; after all results were seen)

Requested by the independent review. Specified after every result had been seen (and after the reviewer's study-level
tabulation of method types), labelled post hoc wherever reported, and none replaces the primary estimate.
1. **Confirmatory detections only.** The coverage measure is recomputed using only detections from result rows with
   `method_type = confirmatory` (row level, joined by `row_id`); class-level and stated detections follow the same rule.
2. **Treated-animal study excluded.** C0412 (some samples from animals under treatment) is removed.
3. **Uncertain periods by boundary.** The studies whose sampling straddles a regulatory boundary are tabulated by
   boundary (5 Aug 2011: P0/P1a; 20 Jul 2018: P1b/P2; 1 Apr 2025: P2/P3), each detection classified in both candidate
   periods.
Outputs: `data_local/outputs/gap_sensitivity.json` (src/25_gap_sensitivity.py).

## D15. Planned narrow-scope sensitivity analysis run late (5 December 2026; logged before it was run)

The second independent review (5 December 2026) found that the sensitivity analysis planned in D7 (reading "all edible
animal tissues" narrowly, as terrestrial meat only) had never been run. It is run now, as planned:
`src/13_regulatory_status.py` also writes `regulatory/fssai_status_lookup_narrow.csv`, in which an "all edible animal
tissues" entry covers meat and poultry meat only (not fish or shrimp/prawn), and `src/25_gap_sensitivity.py` recomputes
the coverage measure with it. Its result was not known when this entry was written. The primary lookup is unchanged.

Result (added after the run): the narrow reading gives the same coverage result as the primary measure (50 detections,
23 not listed).

Also corrected under this entry, before re-running A1: the A1 trajectory label for honey pairs read "MRPL 5 -> 10 ug/kg",
but the 2014 honey value of 5 ug/kg was a tolerance limit set at the LC-MS/MS limit of quantification, not an MRPL. The
label now reads "limit 5 -> MRPL 10 ug/kg" (`src/21_advanced.py`). No count changed.
