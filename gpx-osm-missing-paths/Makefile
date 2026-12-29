# uv: https://docs.astral.sh/uv — deps via `make setup`, run with `uv run`
#
# Country OSM comes from the shared ~/.cache/osm; fetch it only through osm-country.mk.
URL = https://download.geofabrik.de/asia/vietnam-latest.osm.pbf

include ../make/osm-country.mk

.DEFAULT_GOAL := help

# All generated pipeline data (gpx/, output/, clusters/, city OSM clip) lives outside the
# repo, under DATA_DIR. Committed boundary polys stay in-repo under osm/.
DATA_ROOT ?= $(HOME)/Documents/data
DATA_DIR ?= $(DATA_ROOT)/gpx-osm-missing-paths

# City scope: any osmium-compatible .poly under osm/ (or absolute path). Default: HCMC.
OSM_DIR = $(DATA_DIR)/osm
BOUNDARY_POLYGON ?= osm/hcm.poly
CITY := $(basename $(notdir $(BOUNDARY_POLYGON)))
CITY_OSM_PBF := $(OSM_DIR)/$(CITY).osm.pbf
CITY_OSM := $(OSM_DIR)/$(CITY).osm

.PHONY: help setup run country city osm-check \
	gpx process cluster filter-missing name extract triage pipeline from-dir \
	test lint

# Raw GPX source: the GeoParquet export repo set by GPX_DATA_REPO_URL in .env.
# Optional LAT/LON/RADIUS_KM narrows `make gpx` to tracks near one point.

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## .*$$' $(firstword $(MAKEFILE_LIST)) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "OSM defaults: country=$(COUNTRY_OSM_PATH)"
	@echo "              city poly=$(BOUNDARY_POLYGON) → $(CITY_OSM_PBF)"
	@echo "Other city:   make city BOUNDARY_POLYGON=osm/other.poly"
	@echo "Other country: make country URL=https://download.geofabrik.de/…/foo-latest.osm.pbf"

setup: ## Install osmium-tool (Homebrew) and the uv venv
	@command -v osmium >/dev/null || NONINTERACTIVE=1 brew install --yes osmium-tool
	uv sync --all-packages --extra dev
	@echo "✅ Setup complete. Copy env.example → .env if needed."

# --- Shared country PBF (fetched by bin/fetch-osm; no parallel download flow) ---

country: osm-country-fetch ## Ensure country PBF in ~/.cache/osm (weekly launchd also refreshes)

city: setup ## Clip country PBF to BOUNDARY_POLYGON → osm/<city>.osm.pbf (+ .osm)
	@test -f "$(BOUNDARY_POLYGON)" || (echo "Missing poly: $(BOUNDARY_POLYGON)" >&2; exit 1)
	@test -f "$(COUNTRY_OSM_PATH)" || (echo "Missing country PBF: $(COUNTRY_OSM_PATH). Run: make country (or wait for launchd com.arbatov.fetch-osm)" >&2; exit 1)
	@mkdir -p "$(OSM_DIR)"
	osmium extract --polygon="$(BOUNDARY_POLYGON)" --overwrite -o "$(CITY_OSM_PBF)" "$(COUNTRY_OSM_PATH)"
	osmium cat --overwrite "$(CITY_OSM_PBF)" -o "$(CITY_OSM)"
	@echo "✅ City extract: $(CITY_OSM_PBF) (from $(BOUNDARY_POLYGON))"

osm-check: ## Verify country cache + city extract exist
	@test -f "$(COUNTRY_OSM_PATH)" || (echo "Missing $(COUNTRY_OSM_PATH); run: make country" >&2; exit 1)
	@test -f "$(CITY_OSM_PBF)" || (echo "Missing $(CITY_OSM_PBF); run: make city" >&2; exit 1)
	@echo "OK country=$(COUNTRY_OSM_PATH)"
	@echo "OK city=$(CITY_OSM_PBF)"

# --- Pipeline (uses city PBF as OSM_PBF_PATH) ---

gpx: ## Fetch GPX tracks from gpx-data (parquet) into GPX_DIR; optional LAT/LON/RADIUS_KM filter
	uv run gpx-osm fetch-gpx $(if $(LAT),--lat $(LAT)) $(if $(LON),--lon $(LON)) $(if $(RADIUS_KM),--radius-km $(RADIUS_KM))

process: ## Parse/clean GPX → output/segments.*
	uv run gpx-osm process

cluster: ## Cluster overlapping segments
	uv run gpx-osm cluster

filter-missing: osm-check ## Keep only clusters poorly covered by OSM ways
	OSM_PBF_PATH=$(CITY_OSM_PBF) uv run gpx-osm filter-missing

name: osm-check ## POI names for missing clusters
	OSM_PBF_PATH=$(CITY_OSM_PBF) uv run gpx-osm name

extract: osm-check ## JOSM bundles (missing clusters only)
	OSM_PBF_PATH=$(CITY_OSM_PBF) uv run gpx-osm extract

triage: osm-check ## Rank missing clusters; flags the ones that follow a main road
	@OSM_PBF_PATH=$(CITY_OSM_PBF) uv run gpx-osm triage

pipeline: gpx city process cluster filter-missing name extract ## Full pipeline (fetch GPX + city clip + missing-path bundles)

from-dir: ## Setup + country PBF + full pipeline on your own GPX folder: make from-dir GPX_DIR=<dir>
	@test -n "$(GPX_DIR)" || (echo "usage: make from-dir GPX_DIR=<dir with .gpx files>" >&2; exit 1)
	@$(MAKE) --no-print-directory setup country
	@$(MAKE) --no-print-directory city process cluster filter-missing name extract GPX_DIR="$(GPX_DIR)"

test: setup ## Run pytest with coverage
	uv run pytest

lint: ## Ruff + mypy
	uv run ruff check src tests
	uv run mypy src

# Entry point: full pipeline.
run: pipeline ## full pipeline
