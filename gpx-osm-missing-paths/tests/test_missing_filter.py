"""Product gate: which clusters count as missing from OSM."""

import json
import os
from collections.abc import Callable

import pytest
from shapely.geometry import LineString

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.missing_filter import filter_missing, load_osm_paths
from gpx_osm_missing_paths.models import Cluster, GPXSegment, load_clusters_state

MakeCluster = Callable[..., Cluster]
MakeSegments = Callable[..., list[GPXSegment]]


def test_gate_splits_covered_missing_and_few_traces(
    settings: Settings, make_cluster: MakeCluster, make_segments: MakeSegments
) -> None:
    covered = make_cluster("covered", 106.70005)
    missing = make_cluster("missing", 106.7050)
    few_traces = make_cluster("few", 106.7060, traces=1)

    clusters, summary = filter_missing(
        settings,
        [covered, missing, few_traces],
        make_segments(covered, missing, few_traces),
    )

    assert [c.is_missing for c in clusters] == [False, True, False]
    assert covered.osm_coverage_fraction == pytest.approx(1.0)
    assert missing.osm_coverage_fraction == 0.0
    assert few_traces.osm_coverage_fraction == 0.0
    assert summary.clusters_in == 3
    assert summary.covered_skipped == 1
    assert summary.missing_kept == 1
    assert summary.few_traces_skipped == 1

    geojson = json.loads((settings.output_dir / "clusters_missing.geojson").read_text("utf-8"))
    assert [f["properties"]["cluster_id"] for f in geojson["features"]] == ["missing"]
    state = load_clusters_state(settings.output_dir / "clusters_state.json")
    assert [(c.cluster_id, c.is_missing) for c in state] == [
        ("covered", False),
        ("missing", True),
        ("few", False),
    ]


def test_covered_single_trace_counts_as_covered(
    settings: Settings, make_cluster: MakeCluster, make_segments: MakeSegments
) -> None:
    cluster = make_cluster("c", 106.7000, traces=1)
    _, summary = filter_missing(settings, [cluster], make_segments(cluster))
    assert summary.covered_skipped == 1
    assert summary.few_traces_skipped == 0


@pytest.mark.parametrize(
    ("lats", "expected_coverage", "is_missing"),
    [
        # The footway ends at 10.8020, so these lines overlap it for 60% and 30%.
        ((10.8008, 10.8028), 0.6, False),
        ((10.8014, 10.8034), 0.3, True),
    ],
)
def test_partial_coverage_is_compared_with_threshold(
    settings: Settings,
    make_cluster: MakeCluster,
    make_segments: MakeSegments,
    lats: tuple[float, float],
    expected_coverage: float,
    is_missing: bool,
) -> None:
    cluster = make_cluster("partial", 106.7000, lats=lats)
    filter_missing(settings, [cluster], make_segments(cluster))
    # The 12 m buffer extends past the end of the footway, adding about 5%.
    assert cluster.osm_coverage_fraction == pytest.approx(expected_coverage + 0.05, abs=0.02)
    assert cluster.is_missing is is_missing


@pytest.mark.parametrize(
    ("representative_lon", "other_lon", "expected_coverage", "is_missing"),
    [
        (106.7000, 106.7002, 20 / 56, True),  # longest trace mapped, the others not
        (106.7002, 106.7000, 36 / 56, False),  # longest trace unmapped, the others mapped
    ],
)
def test_coverage_uses_every_trace_weighted_by_length(
    settings: Settings,
    make_cluster: MakeCluster,
    make_segments: MakeSegments,
    representative_lon: float,
    other_lon: float,
    expected_coverage: float,
    is_missing: bool,
) -> None:
    cluster = make_cluster("mixed", representative_lon, traces=3, lats=(10.8000, 10.8020))
    segments = make_segments(cluster)
    # Trace lengths are in the ratio 20 : 18 : 18.
    for segment in segments[1:]:
        segment.geometry = LineString([(other_lon, 10.8001), (other_lon, 10.8019)])
    filter_missing(settings, [cluster], segments)
    assert cluster.osm_coverage_fraction == pytest.approx(expected_coverage, abs=0.001)
    assert cluster.is_missing is is_missing


def test_segments_from_another_run_are_rejected(
    settings: Settings, make_cluster: MakeCluster, make_segments: MakeSegments
) -> None:
    cluster = make_cluster("c", 106.7000)
    with pytest.raises(ValueError, match="gpx-osm cluster"):
        filter_missing(settings, [cluster], make_segments(cluster)[1:])


def test_path_outside_match_buffer_is_missing(
    settings: Settings, make_cluster: MakeCluster, make_segments: MakeSegments
) -> None:
    cluster = make_cluster("parallel", 106.7002)  # about 22 m from the footway
    filter_missing(settings, [cluster], make_segments(cluster))
    assert cluster.is_missing is True


def test_major_road_does_not_cover_a_footpath(
    settings: Settings, make_cluster: MakeCluster, make_segments: MakeSegments
) -> None:
    cluster = make_cluster("beside_primary", 106.7100)
    filter_missing(settings, [cluster], make_segments(cluster))
    assert cluster.is_missing is True


def test_osm_without_paths_leaves_clusters_missing(
    settings: Settings, make_cluster: MakeCluster, make_segments: MakeSegments
) -> None:
    settings.resolve_osm_pbf().write_text('<osm version="0.6"></osm>', encoding="utf-8")
    cluster = make_cluster("c", 106.7000)
    filter_missing(settings, [cluster], make_segments(cluster))
    assert cluster.is_missing is True


def test_no_clusters_does_not_need_osm(settings: Settings) -> None:
    settings.resolve_osm_pbf().unlink()
    clusters, summary = filter_missing(settings, [], [])
    assert clusters == []
    assert summary.clusters_in == 0


def test_osm_paths_cache_refreshes_when_extract_changes(settings: Settings) -> None:
    osm_path = settings.resolve_osm_pbf()
    assert list(load_osm_paths(osm_path, settings.output_dir)["osm_id"]) == [10]

    cache_mtime = (settings.output_dir / "osm_paths.parquet").stat().st_mtime
    osm_path.write_text('<osm version="0.6"></osm>', encoding="utf-8")
    os.utime(osm_path, (cache_mtime - 10, cache_mtime - 10))
    assert len(load_osm_paths(osm_path, settings.output_dir)) == 1

    os.utime(osm_path, (cache_mtime + 10, cache_mtime + 10))
    assert load_osm_paths(osm_path, settings.output_dir).empty
