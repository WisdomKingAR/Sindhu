# Sindhu: data we have, and what is left

27 Dec 2026.

## Received and extracted
| State | Year | Units | Source |
|---|---|---|---|
| Maharashtra | 2023 | 353 talukas | https://gsda.maharashtra.gov.in/wp-content/uploads/2025/02/GWRE-State-Report-2022-23_compressed.pdf |
| Maharashtra | 2024 | 359 talukas | https://gsda.maharashtra.gov.in/wp-content/uploads/2025/11/Maharashtra-GWRE-2024.pdf |
| Maharashtra | 2025 | 359 talukas | https://cgwb.gov.in/cgwbpnm/download/2114 |
| Karnataka | 2024 | 237 | https://cgwb.gov.in/cgwbpnm/public/uploads/documents/17482455401275100516file.pdf |
| Gujarat | 2024 | 252 | https://cgwb.gov.in/cgwbpnm/download/1531 |
| Goa | 2025 | 12 | https://cgwb.gov.in/cgwbpnm/download/2104 |
| Kerala | 2024 | 152 blocks | https://cgwb.gov.in/cgwbpnm/download/1622 |

Also received: national compilation 2025 (https://cgwb.gov.in/cgwbpnm/download/1741) and the block-wise category lists for 2023, 2024 and 2025. Category counts in every extracted table match those lists.

## Still to get: ocean data (needed 31 Dec for one chart)
Not downloaded. The server was blocked from the workspace used to prepare these files.

1. Open this link in a normal browser. It asks Ifremer ERDDAP for Arabian Sea surface readings (top 10 dbar), longitude 60 to 77, latitude 6 to 24, the last 12 months, as CSV. The link is untested.

https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv?platform_number,cycle_number,time,latitude,longitude,pres,temp,psal,temp_adjusted,psal_adjusted,temp_qc,psal_qc,temp_adjusted_qc,psal_adjusted_qc,position_qc,data_mode&latitude%3E=6&latitude%3C=24&longitude%3E=60&longitude%3C=77&pres%3C=10&time%3E=2025-12-27T00:00:00Z&time%3C=2026-12-27T23:59:59Z

2. Save it as `argo_arabian_sea_surface.csv` in `data/ocean/`.
3. If it errors, use the form https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.html with the same limits, or the argopy script in 06_BACKEND_IMPLEMENTATION_PLAN.md (also untested).

When using it: for data_mode A or D take the `_adjusted` values, for R take the raw ones, and keep QC flags 1 and 2 only. Cite https://doi.org/10.17882/42182

## Water levels (only if scope allows)
| What | Link | Note |
|---|---|---|
| India-WRIS, official | https://indiawris.gov.in/wris/#/groundWater | Did not open in our test |
| CGWB groundwater data portal | https://gwdata.cgwb.gov.in/public-file-list/Bulletin | Did not open in our test |
| India-WRIS stations, third-party copy | https://bharatlas.com/view/wris_groundwater_levels | Licence points to India-WRIS terms |

## Did not work
- INGRES (https://ingres.iith.ac.in): DNS error on 27 Dec. Do not claim an INGRES integration.
