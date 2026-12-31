"""The only SQL in this feature. Fixed text; values go in as parameters."""

import sqlite3

COVERAGE = """
SELECT MIN(time), MAX(time) FROM argo_profile WHERE basin = :basin
"""

YEARS = """
SELECT DISTINCT substr(time, 1, 4) FROM argo_profile WHERE basin = :basin
"""

SOURCE = """
SELECT title, url, retrieved_on FROM source WHERE source_id = 'argo_gdac'
"""

FLOATS = """
SELECT wmo, time, lat, lon FROM argo_profile
WHERE basin = :basin AND time >= :start AND time < :end
ORDER BY wmo, time
"""

# One row per reading. The metric is picked with CASE so the SQL text never changes.
LEVELS = """
SELECT p.profile_id, p.wmo, p.time, l.pres_dbar,
       CASE :metric WHEN 'temp_c' THEN l.temp_c WHEN 'psal' THEN l.psal END
FROM argo_profile p JOIN argo_level l ON l.profile_id = p.profile_id
WHERE p.basin = :basin AND p.time >= :start AND p.time < :end
  AND l.pres_dbar <= :max_pres
  AND NOT (:metric = 'psal' AND p.wmo = :bad_salinity_wmo)
  AND CASE :metric WHEN 'temp_c' THEN l.temp_c WHEN 'psal' THEN l.psal END
      IS NOT NULL
ORDER BY p.profile_id, l.pres_dbar
"""


def coverage(conn: sqlite3.Connection, basin: str) -> tuple[str | None, str | None]:
    return conn.execute(COVERAGE, {"basin": basin}).fetchone()


def years(conn: sqlite3.Connection, basin: str) -> set[int]:
    return {int(row[0]) for row in conn.execute(YEARS, {"basin": basin})}


def source(conn: sqlite3.Connection) -> tuple[str, str, str] | None:
    return conn.execute(SOURCE).fetchone()


def fetch(conn: sqlite3.Connection, sql: str, params: dict) -> list[tuple]:
    return conn.execute(sql, params).fetchall()
