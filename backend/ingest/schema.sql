-- Copy of docs/02_TRD.md section 4. Change both together.
CREATE TABLE source (
  source_id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL,
  retrieved_on TEXT NOT NULL, note TEXT
);
CREATE TABLE unit (
  unit_id TEXT PRIMARY KEY, state TEXT NOT NULL, district TEXT NOT NULL,
  unit_name TEXT NOT NULL,  -- taluka or block
  unit_type TEXT, lat REAL, lon REAL
);
CREATE TABLE place_alias (
  alias TEXT NOT NULL, lang TEXT NOT NULL, level TEXT NOT NULL,
  state TEXT NOT NULL,
  district TEXT NOT NULL,  -- separates repeated taluka names
  canonical TEXT NOT NULL,
  PRIMARY KEY (alias, level, state, district, canonical)
);
CREATE TABLE gw_assessment (
  unit_id TEXT NOT NULL REFERENCES unit(unit_id),
  assessment_year INTEGER NOT NULL,  -- the report's 'as on' year
  recharge_ham REAL, extractable_ham REAL,
  extract_irrigation_ham REAL, extract_domestic_ham REAL,
  extract_industrial_ham REAL, extract_total_ham REAL,
  assessed_as TEXT,  -- unit the report computed on, e.g. watershed or taluka
  stage_pct REAL, category TEXT, source_id TEXT REFERENCES source(source_id),
  PRIMARY KEY (unit_id, assessment_year)
);
CREATE TABLE argo_profile (
  profile_id TEXT PRIMARY KEY, wmo TEXT NOT NULL, cycle INTEGER,
  time TEXT NOT NULL, lat REAL, lon REAL, basin TEXT NOT NULL,
  data_mode TEXT, source_id TEXT REFERENCES source(source_id)
);
CREATE TABLE argo_level (
  profile_id TEXT NOT NULL REFERENCES argo_profile(profile_id),
  pres_dbar REAL NOT NULL, temp_c REAL, psal REAL,
  PRIMARY KEY (profile_id, pres_dbar)
);
CREATE INDEX ix_unit_place ON unit(state, district);
CREATE INDEX ix_gw_year ON gw_assessment(assessment_year);
CREATE INDEX ix_argo_basin_time ON argo_profile(basin, time);
-- Groundwater sensor readings: one row per sensor per day, faults already removed.
CREATE TABLE water_reading (
  station_id TEXT NOT NULL, station TEXT NOT NULL, agency TEXT NOT NULL,
  district TEXT NOT NULL, day TEXT NOT NULL,
  depth_m REAL NOT NULL,  -- metres below ground, the day's middle value
  source_id TEXT REFERENCES source(source_id),
  PRIMARY KEY (station_id, day)
);
CREATE INDEX ix_water_district_day ON water_reading(district, day);
