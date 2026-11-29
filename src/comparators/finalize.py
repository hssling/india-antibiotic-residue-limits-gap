import csv, json, hashlib, os, sys

D = sys.argv[1]


def W(name):
    return open(os.path.join(D, name), "w", newline="", encoding="utf-8")


# ---- WHO category changes vs 6th revision (quotes verbatim from the 2024 PDF text)
changes = [
    ("Macrolides (14-, 15-, 16-membered ring)", "HPCIA", "CIA", "4.4",
     "Macrolides were reclassified from HPCIA to CIA after a thorough review. Macrolides were not deemed to have "
     "fulfilled the “frequent causes of invasive and life-threatening infections” component of PF2.", 5, 12),
    ("Penicillins (aminopenicillins)", "CIA", "HIA", "4.5",
     "It was determined that C1 no longer applies. This decision resulted in recategorizing this drug class as "
     "highly important antimicrobials (HIA).", 5, 12),
    ("Phosphonic acid derivatives", "CIA", "HPCIA", "4.6",
     "Phosphonic acid derivatives were reclassified from CIA to HPCIA.", 5, 12),
    ("Nitroimidazoles", "IA", "HIA", "4.7",
     "Nitroimidazoles were previously categorized as important, as they were considered to fulfil C1 only in some "
     "geographical settings. However, since therapeutic options to treat anaerobic infections – including "
     "Clostridium (Clostridioides) difficile infection – are limited worldwide, nitroimidazoles have been "
     "reclassified as HIA.", 5, 12),
    ("Ketolides; fidaxomicin (18-membered macrolide); fluorocyclines; aminomethylcyclines; plazomicin",
     "assessed within macrolides / tetracyclines / aminoglycosides", "Authorized for use in humans only", "4.3",
     "Based on this separation, all of these classes were placed in the authorized in humans only group.", 5, 12),
    ("Classes authorized for use in humans only (group as a whole)", "mostly CIA (6th Revision)",
     "Authorized for use in humans only", "5.3.1",
     "Most of these classes were classified as critically important in the 6th Revision (3); however, if approved "
     "for use in food-producing animals in the future, any agent from this group would by default be categorized "
     "as critically important and be subject to further prioritization, as described in section 5.2.2.", 7, 14),
    ("Not medically important for humans (new group)", "selection listed in Annex 2 without evaluation",
     "Not medically important for humans", "4.1.2",
     "This group was added to the main decision-making process, as opposed to placing a selection of these drugs "
     "in Annex 2 as in the previous edition, without evaluation.", 4, 11),
]
with W("who_mia_2024_category_changes.csv") as f:
    w = csv.writer(f)
    w.writerow(["class", "category_6th_revision_2018", "category_mia_2024", "section", "quote", "page", "pdf_page"])
    w.writerows(changes)

# ---- EU 2019/1871 RPA (Annex of consolidated text 02019R1871-20241203)
MU = "μg/kg"
rpa = [
    ("Chloramphenicol", "0.15", "0,15", "", ""),
    ("Malachite green", "0.5", "0,5", "0,5 " + MU + " for the sum of malachite green and leucomalachite green", ""),
    ("Nitrofurans and their metabolites", "0.5", "0,5",
     "0,5 " + MU + " for each of the metabolites of furazolidone (AOZ or 3-amino-2-oxazolidinone), furaltadone "
     "(AMOZ or 3-amino-5-methylmorpholino-2-oxazolidinone), nitrofurantoin (AHD or 1-aminohydantoin), "
     "nitrofurazone (SEM or semicarbazide) and nifursol (DNSH or 3,5-dinitrosalicylic acid hydrazide)",
     "(1) Due to the natural occurrence of SEM in crayfish at levels above the RPA, only levels of AOZ, AMOZ, AHD "
     "and DNSH above the RPA are a clear indication of the illegal use of nitrofurans and their metabolites. The "
     "RPA of 0,5 " + MU + " for SEM in crayfish shall only be applied when the illegal use of nitrofurazone or SEM "
     "on crayfish has been established, i.e. at least one of the other nitrofuran metabolites has been detected. "
     "(2) [added by Reg. (EU) 2024/2858] Due to the occurrence of SEM at levels above the RPA as the consequence of "
     "processing in gelatine, collagen, collagen hydrolysate, hydrolysed cartilage products, spray dried blood "
     "products, whey and milk protein concentrates, caseinates and milk powder (excluding infant formulae and "
     "follow-on formulae) only levels of AOZ, AMOZ, AHD and DNSH above the RPA are a clear indication of the "
     "illegal use of nitrofurans and their metabolites. The RPA of 0,5 " + MU + " for SEM in [those products] "
     "shall only be applied, when the illegal use of nitrofurazone or SEM has been established, i.e. at least one "
     "of the other nitrofuran metabolites has been detected."),
]
with W("eu_2019_1871_rpa.csv") as f:
    w = csv.writer(f)
    w.writerow(["substance", "rpa_ug_per_kg", "rpa_as_printed", "other_provisions", "footnotes", "applies_from",
                "source_version"])
    for r in rpa:
        w.writerow(list(r) + ["2022-11-28 (Article 8)",
                              "02019R1871-20241203 (Annex as replaced by Reg. (EU) 2023/411; footnote 2 added by "
                              "Reg. (EU) 2024/2858)"])


def sha(name):
    h = hashlib.sha256()
    with open(os.path.join(D, name), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def nrows(name):
    with open(os.path.join(D, name), encoding="utf-8") as f:
        return sum(1 for _ in csv.reader(f)) - 1


sources = {
    "retrieved_on": "2026-11-29",
    "note": ("Downloaded files are third-party documents stored as data. CSVs were generated by scripts kept "
             "outside this folder (PyMuPDF find_tables / line coordinates for the PDFs; BeautifulSoup rowspan "
             "expansion for the EU XHTML)."),
    "sources": [
        {"id": "who_mia_2024",
         "title": ("WHO List of Medically Important Antimicrobials: a risk management tool for mitigating "
                   "antimicrobial resistance due to non-human use (WHO MIA List)"),
         "publisher": "World Health Organization",
         "version": ("2024 edition (released 8 Feb 2024); update of the WHO CIA List 6th revision; "
                     "ISBN 978-92-4-008461-2 (electronic)"),
         "url": "https://cdn.who.int/media/docs/default-source/gcp/who-mia-list-2024-lv.pdf?sfvrsn=3320dd3d_2",
         "landing_page": "https://www.who.int/news/item/08-02-2024-who-medically-important-antimicrobial-list-2024",
         "retrieval_note": ("iris.who.int returned HTTP 403 for search and a JavaScript-only DSpace shell for "
                            "bitstream URLs; www.who.int/publications/i/item/9789240084612 returned 404. The PDF "
                            "was taken from the WHO CDN link on the WHO news release; its imprint page carries "
                            "ISBN 978-92-4-008461-2 and the full 41-page text (Tables 1-4)."),
         "date_retrieved": "2026-11-29",
         "saved_filename": "who_mia_list_2024_9789240084612.pdf",
         "sha256": sha("who_mia_list_2024_9789240084612.pdf"),
         "derived_files": {"who_mia_2024_classes.csv": nrows("who_mia_2024_classes.csv"),
                           "who_mia_2024_category_changes.csv": nrows("who_mia_2024_category_changes.csv")}},
        {"id": "codex_cxm2",
         "title": ("Maximum Residue Limits (MRLs) and Risk Management Recommendations (RMRs) for Residues of "
                   "Veterinary Drugs in Foods"),
         "publisher": "Codex Alimentarius Commission (FAO/WHO)",
         "version": ("CXM 2-2024 (Codex listing: LastModified 2024; includes CAC47 (2024) adoptions; PDF "
                     "generated 30 May 2025)"),
         "url": "https://codex.fao.org/restapi/searchstandard/MRL2e.pdf?lang=en&id=41",
         "landing_page": "https://codex.fao.org/codex-texts/find-a-codex-text",
         "retrieval_note": ("Old fao.org/fao-who-codexalimentarius sh-proxy links now 301-redirect to the "
                            "codex.fao.org home page; the current link was taken from the codex.fao.org "
                            "Codex-texts JSON listing (Reference 'CXM 2', LastModified 2024). Secondary web "
                            "sources mention a CAC49 (2026) amendment, but the official listing still serves "
                            "CXM 2-2024."),
         "date_retrieved": "2026-11-29",
         "saved_filename": "codex_CXM_2-2024_MRL2e.pdf",
         "sha256": sha("codex_CXM_2-2024_MRL2e.pdf"),
         "derived_files": {"codex_cxmrl2.csv": nrows("codex_cxmrl2.csv"), "codex_rmr.csv": nrows("codex_rmr.csv")}},
        {"id": "eu_37_2010",
         "title": ("Commission Regulation (EU) No 37/2010 of 22 December 2009 on pharmacologically active "
                   "substances and their classification regarding maximum residue limits in foodstuffs of animal "
                   "origin (consolidated text)"),
         "publisher": "European Union (Publications Office / EUR-Lex)",
         "version": ("Consolidated version 02010R0037-20260816 (16.08.2026); latest consolidation listed in the "
                     "Publications Office SPARQL endpoint on 2026-11-29"),
         "url": "http://publications.europa.eu/resource/cellar/93bc0aef-9b27-11f1-b25c-01aa75ed71a1",
         "eurlex_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02010R0037-20260816",
         "retrieval_note": ("EUR-Lex returned an AWS WAF JavaScript challenge (HTTP 202, empty body) to scripted "
                            "requests; the same consolidated XHTML (EN, DOC_1) was fetched from the Publications "
                            "Office Cellar by content negotiation, after finding the Cellar work for CELEX "
                            "02010R0037-20260816 via SPARQL."),
         "date_retrieved": "2026-11-29",
         "saved_filename": "eu_reg_37_2010_consolidated_02010R0037-20260816.xhtml",
         "sha256": sha("eu_reg_37_2010_consolidated_02010R0037-20260816.xhtml"),
         "derived_files": {"eu_37_2010_antimicrobials.csv": nrows("eu_37_2010_antimicrobials.csv"),
                           "eu_37_2010_table2.csv": nrows("eu_37_2010_table2.csv")}},
        {"id": "eu_2019_1871",
         "title": ("Commission Regulation (EU) 2019/1871 of 7 November 2019 on reference points for action for "
                   "non-allowed pharmacologically active substances present in food of animal origin and "
                   "repealing Decision 2005/34/EC (consolidated text)"),
         "publisher": "European Union (Publications Office / EUR-Lex)",
         "version": ("Consolidated version 02019R1871-20241203 (03.12.2024; amended by Reg. (EU) 2023/411 and "
                     "(EU) 2024/2858)"),
         "url": "http://publications.europa.eu/resource/cellar/32585722-b168-11ef-acb1-01aa75ed71a1",
         "eurlex_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02019R1871-20241203",
         "retrieval_note": ("The act is a 'Commission Regulation', not a 'Commission Implementing Regulation'. "
                            "Fetched from Cellar for the same reason as Regulation 37/2010."),
         "date_retrieved": "2026-11-29",
         "saved_filename": "eu_reg_2019_1871_consolidated_02019R1871-20241203.xhtml",
         "sha256": sha("eu_reg_2019_1871_consolidated_02019R1871-20241203.xhtml"),
         "derived_files": {"eu_2019_1871_rpa.csv": nrows("eu_2019_1871_rpa.csv")}},
    ]}
with open(os.path.join(D, "sources.json"), "w", encoding="utf-8") as f:
    json.dump(sources, f, ensure_ascii=False, indent=2)
for s in sources["sources"]:
    print(s["id"], s["sha256"][:16], s["derived_files"])
