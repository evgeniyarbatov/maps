"""Rank missing clusters for a mapper and flag the ones that only follow a main road."""

from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd
from pyproj import Transformer
from shapely.geometry import LineString

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.missing_filter import extract_ways
from gpx_osm_missing_paths.models import Cluster
from gpx_osm_missing_paths.utils import utm_epsg_for

# The missing-path filter leaves these out, so a run along one looks like a missing path.
MAIN_ROAD_VALUES = {
    f"{kind}{suffix}"
    for kind in ("motorway", "trunk", "primary", "secondary", "tertiary")
    for suffix in ("", "_link")
}


@dataclass
class TriageRow:
    """One missing cluster with the main road it follows most closely, if any."""

    cluster: Cluster
    road_fraction: float
    road_name: str
    follows_road: bool


def _road_match(
    line_utm: LineString, roads_utm: gpd.GeoDataFrame, buffer_m: float
) -> tuple[float, str]:
    """Fraction of the line within ``buffer_m`` of main roads, and the road covering most of it."""
    corridor = line_utm.buffer(buffer_m)
    nearby = roads_utm.iloc[roads_utm.sindex.query(corridor, predicate="intersects")]
    if nearby.empty or line_utm.length == 0:
        return 0.0, ""
    covered = line_utm.intersection(nearby.geometry.buffer(buffer_m).union_all()).length
    shares = nearby.geometry.buffer(buffer_m).intersection(line_utm).length
    best = nearby.iloc[int(shares.argmax())]
    return float(covered / line_utm.length), str(best["name"] or best["highway"])


def triage(settings: Settings, clusters: list[Cluster]) -> list[TriageRow]:
    """Missing clusters, best candidates first: off main roads, then by traces and length."""
    missing = [c for c in clusters if c.is_missing]
    if not missing:
        return []
    roads = extract_ways(settings.resolve_osm_pbf(), MAIN_ROAD_VALUES)
    lon, lat = missing[0].representative_line.coords[0]
    epsg = utm_epsg_for(lon, lat)
    roads_utm = roads.to_crs(epsg=epsg)
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)

    rows = []
    for c in missing:
        line_utm = LineString([to_utm.transform(x, y) for x, y in c.representative_line.coords])
        fraction, name = _road_match(line_utm, roads_utm, settings.main_road_match_buffer_m)
        follows = fraction >= settings.main_road_match_fraction
        rows.append(TriageRow(c, fraction, name, follows))
    return sorted(
        rows,
        key=lambda r: (r.follows_road, -r.cluster.num_gpx_traces, -r.cluster.avg_length_m),
    )


def format_row(row: TriageRow) -> str:
    """One compact line: bundle slug, evidence, location and any main road beside it."""
    c = row.cluster
    middle = c.representative_line.interpolate(0.5, normalized=True)
    text = (
        f"{c.slug or c.cluster_id}  {c.num_gpx_traces} traces, {c.avg_length_m:.0f}m, "
        f"mapped {c.osm_coverage_fraction or 0.0:.0%}, {middle.y:.5f},{middle.x:.5f}"
    )
    return f"{text}, {row.road_fraction:.0%} along {row.road_name}" if row.road_name else text
