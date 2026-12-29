# Uses uv (https://docs.astral.sh/uv) for dependency management — uv sync creates/updates .venv; run commands via uv run, no manual activation.

PYTHON := uv run python

DATA_ROOT ?= $(HOME)/Documents/data
DATA_DIR ?= $(DATA_ROOT)/$(notdir $(CURDIR))
OSM_URL = https://download.geofabrik.de/asia/vietnam-latest.osm.pbf

OSM_DIR := $(DATA_DIR)

.DEFAULT_GOAL := help

include ../make/osm-country.mk

LOCATION ?= 20.9947,105.8679
RADIUS ?= 700
TARGET ?= 883
EPSILON ?= 50

.PHONY: setup lock test run help

setup:
	@uv sync --all-packages

lock:
	@uv lock

test: setup
	@uv run coverage run -m unittest discover -s tests
	@uv run coverage report

run: setup country
	@$(PYTHON) scripts/find_loops.py --pbf $(OSM_DIR)/$(COUNTRY_OSM_FILE) --location $(LOCATION) --radius $(RADIUS) --target $(TARGET) --epsilon $(EPSILON) --out-dir $(DATA_DIR)

help:
	@echo "country - fetch the country OSM extract (one-time)"
	@echo "setup   - uv sync (create/update .venv and install deps)"
	@echo "lock    - uv lock (refresh uv.lock)"
	@echo "test    - run unit tests"
	@echo "run     - loops of TARGET±EPSILON m within RADIUS m of LOCATION=lat,lon -> KML + GPX"
