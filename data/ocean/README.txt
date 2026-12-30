Arabian Sea Argo data used by Sindhu.

Retrieved: 27 Dec 2026, from erddap.ifremer.fr with argopy 1.5.0 ("standard" mode).
Source: Argo GDAC, https://doi.org/10.17882/42182 (free, no account).
Area: longitude 60 to 77 E, latitude 6 to 24 N, 0 to 500 dbar.
Period: January 2023 to 27 December 2026.
Kept: QC flags 1 and 2 only. Data mode A and D use adjusted values, R uses raw.
Loaded: 6308 profiles, 102 floats, 1223950 levels. 2023 to 2025: 4170 profiles. 2026: 2138 profiles
from 78 floats, added on 27 Dec, mostly from the GDAC files because ERDDAP returned an error.

The argo_YYYY-MM.parquet files here are a local copy and are not in git.
Build again from backend/:  python -m ingest.ingest_argo
Add --refresh to download again. Totals may change, because Argo revises old data.

Known problem: float 2902203 has salinity as low as 13 marked as good. It is left
as published.
