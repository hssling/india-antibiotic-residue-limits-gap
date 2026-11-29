# Full-text screening and extraction guide (applies analysis plan v1.0 section 3 and deviations D1-D3)

Set: the 36 records in `search/fulltext_set.csv`. The AI-assisted pass *proposes* a decision, reason and draft
extraction for each record. The author makes the final decision (`author_ft_decision`) and checks the extraction against
the source. The AI never enters author decisions.

## Eligibility (all must hold)

1. Primary study (journal article, thesis, conference paper with data, government or NGO report).
2. Samples of food of animal origin (milk and milk products, meat and meat products, poultry meat, eggs, fish and
   fishery products including shrimp/prawn, honey) collected in India, from farms, collection centres, markets, retail,
   processing or export points. Samples must be field samples of food as produced or sold.
3. One or more antibacterial agents measured (D2: antibacterials including nitrofurans, nitroimidazoles and
   chloramphenicol; studies testing only anthelmintics or other antiparasitics are excluded).
4. The number of samples tested is reported, plus either the number positive or concentrations.

## Exclusion reasons (record the first that applies, in this order)

| Code | Reason |
|---|---|
| E1 | Not a primary study (review, commentary, protocol) |
| E2 | Samples not collected in India (unless Indian-origin food tested abroad, see EXPORT) |
| E3 | Not food of animal origin as produced or sold (feed, water, soil, environment, human samples; experimental animals or withdrawal-period studies) |
| E4 | No antibacterial residue measured (only resistance, only microbiology, only anthelmintics or other drugs) |
| E5 | Method development or validation with no field samples, or with only spiked or fortified samples |
| E6 | Number of samples tested, or number positive or concentrations, not reported |
| E7 | Duplicate report of data already included (keep the most complete report and link the two) |

**EXPORT**: food of Indian origin tested in another country, with India-specific results. Kept and analysed
separately as export evidence.

**Field samples within method papers.** A method paper that also tests real field samples from India, and reports
how many were tested and the results, is eligible (E5 does not apply). Extract only the field-sample results.

## Extraction (one row per study x food x drug or drug class result)

state; district or city; setting (farm, collection centre, retail or market, processing, export, mixed); sampling
years (start-end, or "not reported"; if not reported, record the submission or publication year separately);
food; species; n_tested; n_positive (above LOD or method cut-off); n_above_limit and the limit used (value, unit,
source as stated by authors: FSSAI, Codex, EU, other); concentration summary (mean, SD, median, range, unit);
method type (screening: microbial inhibition, ELISA, rapid kit, TLC; confirmatory: HPLC, LC-MS/MS, or other) and the
specific test; LOD and LOQ; and the exact page, table or figure where each number appears. For each number, give the
verbatim quote or table cell that supports it. Never compute or infer a count that the paper does not state. If a
count is derivable only from a percentage, record the percentage and mark it "derived" with the arithmetic.

## Quality items (adapted JBI prevalence plus method)

Q1 sampling frame described; Q2 sampling method (random or systematic versus convenience); Q3 sample size of at least 20
for each food; Q4 setting and dates described; Q5 confirmatory method used for positives; Q6 validated method with
LOD/LOQ reported; Q7 handling of results below LOQ described. Each item: yes / no / unclear, with a short quote.
