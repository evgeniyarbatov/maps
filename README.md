# maps

Open tools that join GPS traces with OpenStreetMap. They merge tracks into courses, find footpaths missing from OSM, measure how wide a way really is, pull waypoints, and put GPX tracks and geotagged photos on a map. Every tool here works on anyone's traces, not just mine.

## How the pieces fit

```
GPS traces (GPX, or a GeoParquet export repo) ─┐
                                               ├─► gpx-courses ─────────► one course from many tracks
OSM extract + local OSRM ──────────────────────┤   gpx-osm-missing-paths ► JOSM-ready bundles of missing footpaths
                                               ├─► osm-way-width ───────► how wide each way really is
                                               └─► osm-waypoints, vibe-mapping ─► places and the feel of an area
GPX tracks, geotagged photos ──► gpx-map, photo-map ──► on the map
```

## Shared building blocks

- **One OSM country extract**, clipped per city with a `.poly` boundary. It's reused by every OSM folder.
- **Traces as GeoParquet or GPX**: gpx-osm-missing-paths reads either a local folder or a repo set in `.env`.

## Projects

**GPX + OSM**

| Folder | What it does | Run |
|---|---|---|
| [gpx-courses/](gpx-courses) | Merges multiple GPX tracks into one course using OSM and OSRM | `make extract compress` |
| [gpx-osm-missing-paths/](gpx-osm-missing-paths) | Clusters GPX traces to find footpaths missing from OSM and builds JOSM-ready bundles | `make city gpx process cluster` |
| [osm-way-width/](osm-way-width) | Estimates the width of OSM ways from many polylines | `make area way width` |
| [osm-waypoints/](osm-waypoints) | Extracts, validates and describes points of interest from OSM as waypoints | `make extract-osm extract-pois` |
| [footway-loops/](footway-loops) | Finds a self-transcendence running loop (default 883 m) on footpaths in your neighborhood; exports KML and GPX | `make run LOCATION=<lat>,<lon>` |
| [vibe-mapping/](vibe-mapping) | Uses OSM features and a local LLM to learn the vibe of a place | `make area points` |

**On the map**

| Folder | What it does | Run |
|---|---|---|
| [gpx-map/](gpx-map) | Displays GPX track segments on a map, with notebooks and video export | `make run` |
| [photo-map/](photo-map) | Finds geotagged photos on a map | `make extract-photos run` |

**Shared servers**

| Folder | What it does | Run |
|---|---|---|
| [geo-stack/](geo-stack) | OSRM (foot, bicycle) and Overpass for Hanoi, Ho Chi Minh City and Singapore on fixed `localhost` ports | `make setup run` |

## Getting started

`footway-loops` needs no GPX files of your own. It finds a running loop near a point (macOS or Linux with [uv](https://docs.astral.sh/uv/)):

```bash
git clone https://github.com/evgeniyarbatov/maps.git
cd maps/footway-loops
make run LOCATION=<lat>,<lon>
```

The first run downloads the Vietnam extract; set `OSM_URL` to another [Geofabrik](https://download.geofabrik.de/) extract for other countries.

Per-folder run commands, dependencies and cautions for coding agents: [AGENTS.md](AGENTS.md).

Each folder is a standalone project with its own Makefile; Python folders share one uv workspace (`uv sync --all-packages` at the root). OSM extracts and personal GPX files aren't committed: each folder's README says where to put them. `gpx-courses` needs Docker for local OSRM.

Related live sites are kept as their own repos: [gpx-editor](https://github.com/evgeniyarbatov/gpx-editor) and [singapore-streets](https://github.com/evgeniyarbatov/singapore-streets).

## License

[MIT](LICENSE.md)
