# Analysis plan: regulated versus detected - India's antibiotic residue limits against residues reported in food

Version 1.0, frozen 29 November 2026. Author: Siddalingaiah H S (Shridevi Institute of Medical Sciences and Research
Hospital, Tumkur, India). Target journal: Food Control. Any departure from this plan will be reported in
`docs/DEVIATIONS.md` with its date and whether results had been seen.

**Done before freezing:** record counts and the existence of regulatory texts and earlier reviews only
(`docs/FEASIBILITY.md`). No record was screened and no residue result was extracted.

## 1. Background and aims

India regulates antibiotic and other veterinary drug residues in food through the Food Safety and Standards
(Contaminants, Toxins and Residues) Regulations, 2011, amended in 2018, 2020, 2024 and 2026. Indian surveys report
residues in milk, meat, poultry, eggs, fish and honey, but no study has set what is detected against what is regulated.

Aims:
1. Map India's regulatory limits for antibiotics and other veterinary drugs in foods of animal origin over time
   (2011-2026), classify each drug by WHO medical importance, and compare coverage and stringency with Codex
   Alimentarius and European Union limits.
2. Systematically review Indian studies that measured antibiotic residues in foods of animal origin.
3. Quantify the gap between regulated and detected: (a) the share of detected drug-food pairs with no Indian limit at the
   time of sampling; (b) detections of prohibited substances; (c) the prevalence of samples above the applicable limit;
   (d) the medical importance of the drugs detected.
4. Describe how detection, method and exceedance changed around the 2018 and 2024 amendments.

## 2. Regulatory map (aim 1)

**Sources.** Official texts only: the 2011 regulations and each amendment as published in the Gazette of India or by
FSSAI (consolidated compendium versions where they reproduce the gazette text); Codex Alimentarius CX/MRL 2 (maximum
residue limits for veterinary drugs, latest version); Commission Regulation (EU) No 37/2010 (consolidated version) with
Regulation (EU) 2019/1871 for reference points for action; WHO List of Medically Important Antimicrobials (2024).
Secondary transcriptions are not used as sources of limits.

**Unit of analysis.** Drug (or marker residue) x food x species/tissue x period in force. Foods: milk and milk products,
meat and meat products (by species where specified), poultry meat, eggs, fish and fishery products (including shrimp
and prawn), honey. Periods: before 1 August 2018; 1 August 2018 to 31 March 2025; from 1 April 2025; from 1 December 2026.

**Classification.** Each entry is one of: tolerance limit (with value and unit, converted to µg/kg); prohibited
(extraneous maximum residue limit or minimum required performance limit); not listed. Antimicrobials are classified by
the WHO list (authorised for use in humans only; highest priority critically important; critically important; highly
important; important; not medically important). Non-antimicrobial veterinary drugs in the tables (for example
anthelmintics, hormones, sedatives) are counted in a separate descriptive table but excluded from the gap measures.

**Comparisons.** For antimicrobials: number of drug-food pairs with an Indian limit against Codex and EU; for pairs with
limits in both, the ratio of the Indian limit to the Codex and EU limits (stringency: stricter, equal, more permissive);
drugs prohibited in India but with Codex/EU limits, and the reverse.

## 3. Systematic review (aim 2)

Reported following PRISMA 2020.

**Eligibility.** Primary studies (journal articles, theses, conference papers with data, government or NGO reports)
that analysed samples of foods of animal origin collected in India for one or more antibiotics or other antimicrobials,
and reported the number of samples tested and either the number positive or concentrations. Any year to the search date.
Excluded: residues only in animal tissues not sold as food (for example, experimental withdrawal studies), feed, water,
environment or human samples; antimicrobial resistance without residue measurement; method-development studies with
no field samples or only spiked samples; imported samples tested abroad unless the origin was India (kept separately as
export evidence).

**Information sources and search.** PubMed, Europe PMC (including preprints and theses indexed there) and Crossref
(bibliographic queries) from inception; the search strings are fixed in `docs/SEARCH_STRATEGY.md` before searching.
Grey literature: FSSAI surveys and reports, Centre for Science and Environment reports, and the EU RASFF portal for
notifications on Indian consignments for antibiotic residues (export evidence, analysed separately). Reference lists of
included studies are hand-searched. The authors' scoping review record set is used to check completeness.

**Selection.** One reviewer screens titles and abstracts, then full texts, against the eligibility criteria. To measure
reliability with a single reviewer, a random 20% of records at each stage is re-screened blind after an interval of at
least 7 days, and agreement (Cohen's kappa) is reported. Reasons for full-text exclusion are recorded.

**Data extraction.** For each study and each drug-food result: State(s), setting (farm, collection centre, retail,
processing, export), sampling years, food and species, sample size, number positive, concentrations (mean, median,
range), screening or confirmatory method (microbial inhibition, ELISA/rapid kits, HPLC, LC-MS/MS), limits of detection
and quantification, the limit the authors compared against, and the number above it. Every numeric value is extracted
twice on separate occasions and discrepancies are resolved against the source.

**Risk of bias / quality.** An adapted Joanna Briggs Institute prevalence checklist (sampling frame, sample size,
description of setting) plus method items: confirmatory analysis, validated method with reported limits, appropriate
handling of samples below the limit of quantification.

## 4. Gap measures and synthesis (aims 3 and 4)

1. **Regulatory coverage of detections.** For each detected drug-food pair (at least one positive sample), whether India
   had a tolerance limit, a prohibition, or no listing in the period in which the samples were collected; reported as a
   share of pairs and of studies, by food and WHO category.
2. **Prohibited substances.** Number and share of studies, and of samples where reported, with detections of
   substances prohibited at the time of sampling.
3. **Exceedance.** For studies reporting concentrations or counts above a limit, the proportion of samples above the
   Indian limit in force (re-derived from reported concentrations where possible, rather than the authors' chosen limit);
   pooled by food with random-effects meta-analysis of proportions (logit transformation; Clopper-Pearson CIs for
   single studies), with heterogeneity (tau-squared, I-squared, prediction intervals). Subgroups: food, confirmatory
   versus screening methods, setting, period (before or after August 2018). Studies with only screening results are
   reported separately as "positive on screening", not as exceedance.
4. **Medical importance.** Share of detections that are highest-priority critically important antimicrobials.
5. **Time.** Detection and exceedance by sampling period around August 2018 and April 2025, described with the change
   in methods; no causal claim.

**Sensitivity analyses:** confirmatory methods only; studies at low risk of bias only; authors' own limit instead of the
re-derived Indian limit; excluding studies with fewer than 20 samples.

**Software.** Python 3 (pandas, statsmodels) for data handling and meta-analysis; the code and the extracted datasets
are released with the paper.

## 5. Outputs

Regulatory map table (India, Codex, EU) and figure (drug x food matrix by period); PRISMA flow diagram; characteristics of
included studies; gap measures table; forest plots of exceedance by food; figure of detected drugs by WHO category and
regulatory status.

## 6. Journal

Food Control (Elsevier; hybrid, no fee on the subscription route).
