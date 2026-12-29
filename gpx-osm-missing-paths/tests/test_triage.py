"""Triage: main-road runs are set apart, real candidates come first."""

from collections.abc import Callable

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.models import Cluster
from gpx_osm_missing_paths.triage import format_row, triage


def test_run_along_a_main_road_is_flagged_with_its_name(
    settings: Settings, make_cluster: Callable[..., Cluster]
) -> None:
    [row] = triage(settings, [make_cluster("road", 106.7101, is_missing=True)])
    assert row.follows_road
    assert row.road_name == "Đường Lê Lợi"
    assert "100% along Đường Lê Lợi" in format_row(row)


def test_path_that_only_starts_at_a_main_road_stays_a_candidate(
    settings: Settings, make_cluster: Callable[..., Cluster]
) -> None:
    # The road ends at 10.8020, so most of this path lies beyond it.
    cluster = make_cluster("beyond", 106.7100, lats=(10.8015, 10.8050), is_missing=True)
    [row] = triage(settings, [cluster])
    assert not row.follows_road
    assert 0 < row.road_fraction < 0.7


def test_candidates_come_first_and_covered_clusters_are_left_out(
    settings: Settings, make_cluster: Callable[..., Cluster]
) -> None:
    rows = triage(
        settings,
        [
            make_cluster("road", 106.7100, traces=9, is_missing=True),
            make_cluster("few", 106.7200, traces=2, is_missing=True),
            make_cluster("many", 106.7400, traces=5, is_missing=True),
            make_cluster("covered", 106.7000, is_missing=False),
        ],
    )
    assert [r.cluster.cluster_id for r in rows] == ["many", "few", "road"]
