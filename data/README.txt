Data for Sindhu (PS38). Reports supplied by the team on 27 Dec 2026. Tables extracted from them the same day.

reports/                            source link (see docs/DATA_LINKS.md)
  Maharashtra-GWRE-2023.pdf         https://gsda.maharashtra.gov.in/wp-content/uploads/2025/02/GWRE-State-Report-2022-23_compressed.pdf
  Maharashtra-GWRE-2024.pdf         https://gsda.maharashtra.gov.in/wp-content/uploads/2025/11/Maharashtra-GWRE-2024.pdf
  Maharashtra-GWRE-2025.pdf         https://cgwb.gov.in/cgwbpnm/download/2114
  Karnataka-GWRA-2024.pdf           https://cgwb.gov.in/cgwbpnm/public/uploads/documents/17482455401275100516file.pdf
  Gujarat-GWRA-2024.pdf             https://cgwb.gov.in/cgwbpnm/publication-detail/1531
  Goa-GWRA-2025.pdf                 https://cgwb.gov.in/cgwbpnm/public/publication-detail/2104
  Kerala-GWRA-2024.pdf              https://cgwb.gov.in/cgwbpnm/download/1622
  India-National-Compilation-2025.pdf  https://cgwb.gov.in/cgwbpnm/download/1741  (reference, not extracted)

blockwise_lists/                    national category lists (no figures), 2023, 2024, 2025
  2023 and 2024: https://cgwb.gov.in/cgwbpnm/public/uploads/documents/17365120091489421832file.pdf and .../17365121771867268670file.pdf
  2025: https://cgwb.gov.in/cgwbpnm/public/uploads/documents/1767356717630008751file.pdf

tables/ (ham = hectare metre)       rows
  maharashtra_2025_taluka.csv        359
  maharashtra_2024_taluka.csv        359
  maharashtra_2023_taluka.csv        353
  karnataka_2024_taluka.csv          237
  gujarat_2024_taluka.csv            252
  goa_2025_taluka.csv                 12   typed by hand from a table image
  kerala_2024_block.csv              152   unit is BLOCK, not taluka
  all_states_taluka.csv             1724   all of the above, common columns
  blockwise_categories_2023_2025.csv 3027  five western states only, from blockwise_lists/
  hand_check_10_talukas.csv           10   open the PDF page shown, compare, fill matches_report

Checks done
- Category counts of all seven tables match the block-wise lists for that state and year.
- Unit by unit, every name that matched (all but a few) has the same category. Disagreements: 0.
- Totals match the state reports (bcm, extractable / extraction): MH 2025 31.99 / 16.57, MH 2024 31.15 / 16.50,
  MH 2023 30.95 / 16.66, Karnataka 16.88 / 11.55, Gujarat 25.58 / 13.86, Kerala 5.13 / 2.76. Goa column totals match.
- These check extraction against published documents. They do not check that the government estimates are right.

Notes
- Years differ by state. Figures: MH 2023-2025, Goa 2025, Karnataka, Gujarat, Kerala 2024. Say the year in every answer.
- Maharashtra, Daryapur is saline: no stage value.
- Karnataka, Gujarat and Kerala 2025: categories only (block-wise list), no figures yet.
- Maharashtra is assessed by watershed and apportioned to talukas; a few city units are marked urban_area.
- Maharashtra 2025 uses new district names (for example Ahilyanagar for Ahmednagar). 52 units do not match 2024 until the names are mapped.
- Gujarat, Valia: category not printed in the row, set from stage. Surat Urban: one recharge value is corrupt and left blank.
- District and unit spellings are as each report prints them, so match names across years with care.

Also used by the app, and not in git:
- Ocean: Argo profiles for the Arabian Sea. See ocean/README.txt.
- Water levels: 2026 sensor readings from the National Water Data Portal, kept only from 0 to 100 m
  below ground. Build from backend/:  python -m ingest.ingest_levels
