"""Shared fixtures: a tiny synthetic OSM extract and clusters placed around it."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from shapely.geometry import LineString

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.models import Cluster, GPXSegment
from gpx_osm_missing_paths.utils import geometry_bbox, line_length_m

# At this latitude 0.0001 degrees is about 11 m in both directions.
# Footway 10 runs north along lon 106.7000, primary road 11 along lon 106.7100.
OSM_XML = """<?xml version='1.0' encoding='UTF-8'?>
<osm version="0.6">
  <node id="1" lat="10.8000" lon="106.7000"/>
  <node id="2" lat="10.8020" lon="106.7000"/>
  <node id="3" lat="10.8000" lon="106.7100"/>
  <node id="4" lat="10.8020" lon="106.7100"/>
  <node id="5" lat="10.8010" lon="106.7203">
    <tag k="amenity" v="cafe"/>
    <tag k="name" v="Cà Phê Đỏ"/>
  </node>
  <node id="6" lat="10.8010" lon="106.7198">
    <tag k="amenity" v="bench"/>
  </node>
  <node id="20" lat="10.8000" lon="106.7302"/>
  <node id="21" lat="10.8000" lon="106.7304"/>
  <node id="22" lat="10.8002" lon="106.7304"/>
  <node id="23" lat="10.8002" lon="106.7302"/>
  <way id="10">
    <nd ref="1"/><nd ref="2"/>
    <tag k="highway" v="footway"/>
  </way>
  <way id="11">
    <nd ref="3"/><nd ref="4"/>
    <tag k="highway" v="primary"/>
    <tag k="name" v="Đường Lê Lợi"/>
  </way>
  <way id="12">
    <nd ref="20"/><nd ref="21"/><nd ref="22"/><nd ref="23"/><nd ref="20"/>
    <tag k="leisure" v="park"/>
    <tag k="name" v="Công viên Xanh"/>
  </way>
</osm>
"""


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Default knobs, with every path inside ``tmp_path`` and no ``.env`` influence."""
    osm_path = tmp_path / "city.osm"
    osm_path.write_text(OSM_XML, encoding="utf-8")
    return Settings(
        _env_file=None,
        osm_cache_dir=tmp_path / "cache",
        osm_dir=tmp_path / "osm",
        osm_pbf_path=osm_path,
        gpx_dir=tmp_path / "gpx",
        clusters_dir=tmp_path / "clusters",
        output_dir=tmp_path / "output",
        min_cluster_traces=2,
        missing_coverage_threshold=0.45,
        existing_path_match_buffer_m=12.0,
        poi_search_radius_m=50.0,
        min_poi_distance_m=10.0,
    )


@pytest.fixture
def make_cluster() -> Callable[..., Cluster]:
    """Factory for a straight north-south cluster at a given longitude."""

    def _make(
        cluster_id: str,
        lon: float,
        traces: int = 2,
        lats: tuple[float, float] = (10.8000, 10.8018),
        is_missing: bool | None = None,
    ) -> Cluster:
        line = LineString([(lon, lats[0]), (lon, lats[1])])
        length = line_length_m(line)
        return Cluster(
            cluster_id=cluster_id,
            segment_ids=[f"{cluster_id}_s{i}" for i in range(traces)],
            representative_line=line,
            num_gpx_traces=traces,
            avg_length_m=length,
            min_length_m=length,
            max_length_m=length,
            total_length_m=length * traces,
            representative_length_m=length,
            bbox=geometry_bbox(line),
            source_files=[f"{cluster_id}_{i}.gpx" for i in range(traces)],
            is_missing=is_missing,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        )

    return _make


@pytest.fixture
def make_segments() -> Callable[..., list[GPXSegment]]:
    """Factory for member segments; each follows its cluster's representative line."""

    def _make(*clusters: Cluster) -> list[GPXSegment]:
        return [
            GPXSegment(
                segment_id=segment_id,
                source_file=Path(source_file),
                original_file=source_file,
                track_index=0,
                segment_index=0,
                chunk_index=0,
                geometry=c.representative_line,
                length_m=c.representative_length_m,
                num_points=len(c.representative_line.coords),
                bbox=c.bbox,
            )
            for c in clusters
            for segment_id, source_file in zip(c.segment_ids, c.source_files, strict=True)
        ]

    return _make
