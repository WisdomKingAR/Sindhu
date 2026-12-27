# Sindhu (PS38): research notes

Saved 27 Dec 2026. Tags: **verified** (read in a source), **inference**, **unknown**.

## Event (verified, webathon.mhsscoe.acm.org, copy of 25 Dec)
- Round 1 online 2 Jan 2027; shortlist 5 Jan; offline finale 21 Jan, 9:00 AM, MHSSCOE Byculla.
- Exactly 4 members. Software only. Unauthorised third-party code disqualifies. The site says nothing about AI tools.
- At most 7 slides including 2 intro slides. The site accepts PPT/PPTX or PDF; the template says PDF only. Use PDF.
- Judging: innovation, technical execution, user experience and design, relevance, presentation.
- The Unstop page returned no content to our fetch, so it is **unknown** whether it says anything more.

## Data
- INGRES: https://ingres.iith.ac.in. No documented public API found. Portal access and exports: **unknown**.
- 2025 national compilation (verified): https://cgwb.gov.in/GWRA/GWRA_2025.pdf
- 2024 state CSVs, third-party copy (check against official): https://data.opencity.in/dataset/national-compilation-on-dynamic-ground-water-resources-of-india-2024
- Karnataka assesses by taluk (verified, CGWB 2024 state report): https://cgwb.gov.in/cgwbpnm/public/uploads/documents/17482455401275100516file.pdf
- Gujarat: taluka (verified from a CGWB document): https://cgwb.gov.in/cgwbpnm/download/1422
- Maharashtra: assessed by watershed and apportioned to talukas in both 2023 and 2024 (verified, both GSDA state reports). The 2024 report compares the two years taluka by taluka.
- Goa: assessed by taluk (verified, Goa 2025 report). Kerala: assessed by block (verified, Kerala 2024 report; 152 blocks extracted 27 Dec). Maharashtra 2025 (359) also extracted. Category counts for all five states match the CGWB block-wise lists of the same year.
- Taluka tables extracted 27 Dec (verified against report totals): Maharashtra 2023 (353) and 2024 (359), Karnataka 2024 (237), Gujarat 2024 (252), Goa 2025 (12). Between Maharashtra 2023 and 2024, 22 talukas improved, none deteriorated, and 6 urban units are new. Goa's table is an image and was typed by hand. A 10-taluka hand check by the team is **pending**.
- On 27 Dec the team's browser could not open ingres.iith.ac.in (DNS error) or the Kerala link on www.cgwb.gov.in (SSL error).
- Argo: argopy and INCOIS ERDDAP; cite https://doi.org/10.17882/42182.

## Prior work
See `claude/webathon3_ps38_existing_solutions.md`. INGRES chatbots and Argo chat projects already exist, so "first" and "only" are not claimable.

Published work, read on 27 Dec, is summarised in `sindhu/RELATED_WORK.md`, and the paper shortlist is in `sindhu/IEEE_SHORTLIST.md`. Short version: Argo chat with validated SQL (AquaRAG) and with arithmetic in code (SeaSense) are already published. The literature search also found a preprint using a bounded plan compiled to SQL (arXiv 2608.16663, not peer reviewed). Our design is not new; our case rests on measured answer correctness and refusal per language.

## Models and languages
- IndicDBBench execution accuracy, as given by our earlier research report (re-check the paper before citing): English 64.6%, Hindi 55.5%, Marathi 54.7%. This is free text-to-SQL, not our query-plan design.
- IndicTrans2 lists 22 scheduled languages; Sarvam lists Konkani for speech-to-text and translation (vendor claims).
- Quality of our planner in any language: **unknown** until tested.

## IEEE Xplore queries, round 1 (team exports CSV)
| # | Query | Why |
|---|---|---|
| Q1 | ("natural language interface" OR "text-to-SQL") AND (Hindi OR Indic OR multilingual OR "code-mixed") | Questions in Indian languages |
| Q2 | ("text-to-SQL" OR "semantic parsing") AND ("large language model") AND (template OR "intermediate representation" OR safety) | Support for query plans over free SQL |
| Q3 | ("large language model") AND hallucination AND (numerical OR tabular OR "structured data") AND (verification OR template) | The placeholder rule |
| Q4 | (chatbot OR "conversational" OR "large language model") AND (ocean OR oceanographic OR Argo OR NetCDF) | Ocean data assistants |
| Q5 | (chatbot OR "large language model" OR "decision support") AND (groundwater OR "water resources") | Water data assistants |
| Q6 | ("text-to-SQL" OR "question answering") AND (unanswerable OR abstention OR refusal) | Refusal testing |

Filters: 2020-2026, journals and conferences. Export the results as CSV (title, authors, year, abstract, DOI). Round 2 narrows from those rows.

A separate literature search ran on 27 Dec. What matters from it is under Prior work and in `sindhu/RELATED_WORK.md`.
