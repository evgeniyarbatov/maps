"""POI ranking keeps distinct nearby landmarks measured in metres (#15)."""

from datetime import UTC, datetime

import geopandas as gpd
from shapely.geometry import LineString, Point

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.models import Cluster
from gpx_osm_missing_paths.namer import rank_pois_for_cluster

LINE = LineString([(106.7000, 10.7700), (106.7020, 10.7700)])


def _cluster() -> Cluster:
    return Cluster(
        cluster_id="c1",
        segment_ids=["s1"],
        representative_line=LINE,
        num_gpx_traces=1,
        avg_length_m=200.0,
        min_length_m=200.0,
        max_length_m=200.0,
        total_length_m=200.0,
        representative_length_m=200.0,
        bbox=tuple(LINE.bounds),
        source_files=["a.gpx"],
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _pois(*rows: tuple[int, str, str, float, float]) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        [
            {
                "osm_id": osm_id,
                "osm_type": "node",
                "name": name,
                "category": category,
                "geometry": Point(lon, lat),
            }
            for osm_id, name, category, lon, lat in rows
        ],
        geometry="geometry",
        crs="EPSG:4326",
    )


def _named_ways() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")


def test_pois_about_95_metres_apart_are_both_kept():
    pois = _pois(
        (1, "Park", "leisure=park", 106.7005, 10.7701),
        (2, "Cafe", "amenity=cafe", 106.7014, 10.7701),
    )
    ranked, _ = rank_pois_for_cluster(_cluster(), pois, _named_ways(), Settings(_env_file=None))
    assert {p.name for p in ranked} == {"Park", "Cafe"}


def test_pois_closer_than_min_poi_distance_are_duplicates():
    pois = _pois(
        (1, "Park", "leisure=park", 106.7005, 10.7701),
        (2, "Cafe", "amenity=cafe", 106.7014, 10.7701),
        (3, "Cafe 2", "amenity=cafe", 106.7014, 10.77014),
    )
    ranked, _ = rank_pois_for_cluster(_cluster(), pois, _named_ways(), Settings(_env_file=None))
    assert [p.name for p in ranked] == ["Park", "Cafe"]
