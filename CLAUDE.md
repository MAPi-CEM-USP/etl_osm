# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Analysis-tier repo (notebooks + one helper module; no tests, linting or packaging). It extracts OpenStreetMap features per Brazilian municipality (IBGE `CD_MUN`) with osmnx, exports them as Parquet + PMTiles, and renders Folium maps published under `docs/` (static site with a municipality/theme dropdown).

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

There is no build or test command. Work happens by running notebooks top to bottom from the repo root (paths are relative to it). After changing `extract_features.py`, restart the kernel — notebooks use `from extract_features import *`.

## Pipeline

1. **`etl_features.ipynb`** — main ETL. Loads `Dados/BR_Municipios_2024.zip` (IBGE shapefile read via `zip://`), builds `selected_ibge` from an explicit `selected_cd_mun` list (never an implicit full-country run; missing codes must fail fast), defines tag dictionaries, then loops over municipalities calling `process_key(...)`. `SKIP_EXISTING` at the top skips municipalities whose parquet + HTML already exist.
2. **`merge_outputs.ipynb`** — posterior merge per thematic group. `merge_scope = "selected"` (uses `selected_cd_mun`) or `"all"`. Normalizes columns to a common schema (`id, source, id_source, name, category, tag_label, category_label, ...`) using `Dados/Camadas.csv` for Portuguese labels and a `CATEGORY_WHITELISTS` dict to drop values not in the extraction definitions. PMTiles are regenerated from the merged GeoDataFrame, not binary-merged.
3. **`analysis_outputs.ipynb`** — ad-hoc inspection of outputs.

`plan.md` records the design decisions behind the mandatory-`cd_mun` / theme-first layout.

## `extract_features.py` architecture

- `process_key(key, tags, city_geom, ..., cd_mun, theme_name, use_custom_type, custom_type, skip_existing)` is the entry point. `key=None` queries all keys of `tags` at once; otherwise only `tags[key]`. "No matching features" errors are swallowed (returns `None`); other errors propagate.
- `fetch_and_process_features` fetches by the municipality **bbox** (`features_from_bbox`), reprojects to `CRS_LOCAL_UTM` (31983), converts polygons to centroids, then filters to features strictly `within` the municipality polygon in WGS84. Network errors retry with a 1-hour wait (`wait_seconds=3600`).
- Custom categorization (`custom_type` = `'bike' | 'footway' | 'public_transport'`) adds a `_type` column via `_categorize_*_features`; each has matching `*_INFRASTRUCTURE_COLORS` / `*_DASH_LINES` constants used by `create_map` for styling and legend. `merge_outputs.ipynb` imports these same categorizers — keep signatures stable.
- **Theme → group routing:** `THEME_GROUP_MAPPING` / `get_group_for_theme` map OSM themes (e.g. `amenity_school`, `shop`) into groups `equipments`, `commercial`, `infrastructure`; special themes (`bike_tags`, `footway_tags`, `public_transport_tags`, `water`) pass through unchanged. Adding a new theme means updating this mapping, the tag dicts in the ETL notebook, and the whitelist in the merge notebook.
- `save_files` writes, for each group:
  - `Dados/Saída/{group}/features_{cd_mun}.parquet` and `.pmtiles` (data: theme-first)
  - `docs/mapas/{cd_mun}/{group}/features_map.html` (docs: municipality-first)
  - and upserts `docs/mapas/manifest.json`, which drives the dropdown in `docs/index.html` (`docs/municipios.json` holds municipality names).
  IDs are cast to `str` before Parquet export to avoid PyArrow mixed-type failures.

`tags_alimentacao.py` is a standalone dictionary of food-establishment OSM tags by category (`TAGS_POR_CATEGORIA`, `tags_osmnx()`, `categorizar()`), mirroring Overture Places category views so OSM × Overture counts pair up.

## Conventions and gotchas

- `cd_mun` is always handled as a string.
- Merged outputs actually go to `Dados/Saída/_merged/{group}/features_merged.{parquet,pmtiles}`.
- `Dados/` and `cache/` (osmnx cache) are git-ignored; `docs/mapas/**` HTML maps and `manifest.json` are committed and change whenever the ETL runs.
- Code comments and docstrings are in Portuguese; keep that.
