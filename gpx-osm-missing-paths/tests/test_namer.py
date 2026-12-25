"""Naming: landmarks and streets near a missing cluster become its name and slug."""

import json
from collections.abc import Callable

import pytest

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.models import Cluster, load_clusters_state
from gpx_osm_missing_paths.namer import (
    generate_human_name,
    load_named_ways,
    load_pois,
    name_clusters,
)

MakeCluster = Callable[..., Cluster]


def test_loads_named_landmarks_and_streets_only(settings: Settings) -> None:
    osm_path = settings.resolve_osm_pbf()
    pois = load_pois(osm_path, settings.output_dir)
    assert dict(zip(pois["name"], pois["category"], strict=True)) == {
        "Cà Phê Đỏ": "amenity=cafe",
        "Công viên Xanh": "leisure=park",
    }
    assert set(pois.geometry.geom_type) == {"Point"}
    assert list(load_named_ways(osm_path, settings.output_dir)["name"]) == ["Đường Lê Lợi"]


def test_names_missing_clusters_from_nearby_features(
    settings: Settings, make_cluster: MakeCluster
) -> None:
    cafe = make_cluster("cafe", 106.7200, is_missing=True)
    cafe_again = make_cluster("cafe_again", 106.7201, is_missing=True)
    park = make_cluster("park", 106.7300, is_missing=True)
    street = make_cluster("street", 106.7102, is_missing=True)
    remote = make_cluster("remote", 106.7500, is_missing=True)
    covered = make_cluster("covered", 106.7200, is_missing=False)

    _, summary = name_clusters(settings, [cafe, cafe_again, park, street, remote, covered])

    assert cafe.human_name == "Footpath near Cà Phê Đỏ"
    assert cafe.slug == "footpath_near_ca_phe_do"
    assert cafe_again.slug == "footpath_near_ca_phe_do_02"
    assert park.human_name == "Footpath near Công viên Xanh"
    assert street.human_name == "Footpath off Đường Lê Lợi"
    assert remote.human_name == "Footpath remote"
    assert covered.human_name is None
    assert summary.clusters_named == 3
    assert summary.clusters_without_poi == 2

    geojson = json.loads((settings.output_dir / "named_clusters.geojson").read_text("utf-8"))
    assert len(geojson["features"]) == 5
    state = load_clusters_state(settings.output_dir / "clusters_state.json")
    assert state[0].nearby_pois[0].name == "Cà Phê Đỏ"
    assert state[-1].slug is None


def test_nothing_missing_does_not_need_osm(settings: Settings, make_cluster: MakeCluster) -> None:
    settings.resolve_osm_pbf().unlink()
    _, summary = name_clusters(settings, [make_cluster("covered", 106.7200, is_missing=False)])
    assert summary.clusters_named == 0


@pytest.mark.parametrize(
    ("length_m", "expected"), [(59, "Shortcut c"), (60, "Footpath c"), (401, "Path c")]
)
def test_descriptor_follows_length(
    make_cluster: MakeCluster, length_m: float, expected: str
) -> None:
    cluster = make_cluster("c", 106.7200).model_copy(update={"representative_length_m": length_m})
    assert generate_human_name(cluster, [], None) == expected
