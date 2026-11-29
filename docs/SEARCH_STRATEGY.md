# Search strategy (fixed with analysis plan v1.0; run by `src/01_search.py` after the freeze)

All searches cover inception to the run date, with no language filter (non-English records are listed and screened on
title and abstract). Raw results are saved with the date and the exact query string.

## PubMed (E-utilities)

```
(antibiotic*[tiab] OR antimicrobial*[tiab] OR "veterinary drug*"[tiab] OR "drug residue*"[tiab] OR tetracycline*[tiab]
 OR oxytetracycline[tiab] OR chlortetracycline[tiab] OR doxycycline[tiab] OR sulfonamide*[tiab] OR sulphonamide*[tiab]
 OR sulfa*[tiab] OR quinolone*[tiab] OR fluoroquinolone*[tiab] OR enrofloxacin[tiab] OR ciprofloxacin[tiab]
 OR chloramphenicol[tiab] OR nitrofuran*[tiab] OR "beta-lactam*"[tiab] OR penicillin*[tiab] OR amoxicillin[tiab]
 OR ampicillin[tiab] OR aminoglycoside*[tiab] OR gentamicin[tiab] OR streptomycin[tiab] OR colistin[tiab]
 OR macrolide*[tiab] OR tylosin[tiab] OR erythromycin[tiab] OR "Anti-Bacterial Agents"[mh] OR "Drug Residues"[mh])
AND
(residue*[tiab] OR "Drug Residues"[mh] OR MRL[tiab] OR "maximum residue limit*"[tiab] OR "tolerance limit*"[tiab])
AND
(milk[tiab] OR dairy[tiab] OR meat[tiab] OR chicken[tiab] OR poultry[tiab] OR broiler*[tiab] OR egg[tiab] OR eggs[tiab]
 OR fish[tiab] OR shrimp*[tiab] OR prawn*[tiab] OR aquaculture[tiab] OR seafood[tiab] OR honey[tiab] OR pork[tiab]
 OR mutton[tiab] OR chevon[tiab] OR "Food Contamination"[mh] OR "Food Analysis"[mh])
AND
(India[tiab] OR Indian[tiab] OR India[mh] OR <each State and Union Territory name>[tiab] OR <metropolitan cities>[tiab])
```

State and Union Territory names (all 36) and the cities Delhi, Mumbai, Kolkata, Chennai, Hyderabad, Bengaluru,
Bangalore, Ahmedabad, Pune, Ludhiana, Kochi and Guwahati are expanded in the script.

## Europe PMC (REST API)

The same four blocks applied to `TITLE_ABS:` fields with Europe PMC syntax (truncation with `*`, phrases in quotes), all
sources (including preprints, theses and agricultural records indexed there).

## Crossref (REST API, bibliographic query)

Crossref has no Boolean search, so fixed queries are run and the top 100 results of each are screened:
"antibiotic residues milk India"; "antibiotic residues dairy India"; "antibiotic residues chicken meat India";
"antibiotic residues poultry India"; "antibiotic residues broiler India"; "antibiotic residues eggs India";
"antibiotic residues fish India"; "antibiotic residues shrimp India"; "antibiotic residues honey India";
"tetracycline residues India"; "sulfonamide residues India"; "fluoroquinolone residues India";
"chloramphenicol residues India"; "nitrofuran residues India"; "veterinary drug residues India".

## Grey literature

- FSSAI: national surveys and surveillance reports on milk, meat, poultry, fish and honey (fssai.gov.in reports pages).
- Centre for Science and Environment laboratory reports (antibiotics in chicken, honey).
- EU RASFF portal: notifications with India as origin country and hazard category "residues of veterinary medicinal
  products", all years available (export evidence, analysed separately).
- Reference lists of included studies; citations of included studies via Crossref "is-referenced-by" where available.

## Completeness check

Records in the authors' scoping review set (`jhsr/search/included_records.csv`) that mention residues are compared with
the records found here; any eligible study missed by the search is added and reported as found by the check.
