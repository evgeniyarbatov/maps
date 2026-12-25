"""GPX cleaning: street-sized chunks, and bad fixes judged against the boundary poly."""

from datetime import datetime
from pathlib import Path

import pytest

from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.gpx_processor import _split_points_by_distance, process
from gpx_osm_missing_paths.utils import haversine_m

LON_PER_100M = 0.0009  # roughly 100m eastward at the equator


def _points(n: int) -> list[tuple[float, float, datetime | None]]:
    return [(LON_PER_100M * i, 0.0, None) for i in range(n)]


def test_short_trace_is_a_single_chunk() -> None:
    points = _points(6)  # ~500m
    chunks = _split_points_by_distance(points, chunk_length_m=750.0)
    assert len(chunks) == 1
    assert chunks[0] == points


def test_long_trace_splits_into_multiple_chunks() -> None:
    points = _points(301)  # ~30km
    chunks = _split_points_by_distance(points, chunk_length_m=750.0)

    assert len(chunks) > 5
    for chunk in chunks:
        length_m = sum(
            haversine_m(chunk[i][0], chunk[i][1], chunk[i + 1][0], chunk[i + 1][1])
            for i in range(len(chunk) - 1)
        )
        assert length_m <= 850.0  # chunk_length_m plus one point's worth of slack


def test_consecutive_chunks_share_boundary_point() -> None:
    points = _points(50)
    chunks = _split_points_by_distance(points, chunk_length_m=200.0)
    assert len(chunks) > 1
    for a, b in zip(chunks, chunks[1:], strict=False):
        assert a[-1] == b[0]


def test_empty_and_single_point_inputs() -> None:
    assert _split_points_by_distance([], chunk_length_m=750.0) == []
    single: list[tuple[float, float, datetime | None]] = [(0.0, 0.0, None)]
    assert _split_points_by_distance(single, chunk_length_m=750.0) == [single]


BERLIN_POLY = """berlin
1
  13.0 52.3
  13.8 52.3
  13.8 52.7
  13.0 52.7
END
END
"""


def _write_gpx(path: Path, lon_lats: list[tuple[float, float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    trkpts = "".join(f'<trkpt lon="{lon}" lat="{lat}"/>' for lon, lat in lon_lats)
    path.write_text(
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><trkseg>{trkpts}</trkseg></trk></gpx>",
        encoding="utf-8",
    )


@pytest.fixture
def berlin_settings(settings: Settings, tmp_path: Path) -> Settings:
    poly = tmp_path / "berlin.poly"
    poly.write_text(BERLIN_POLY, encoding="utf-8")
    return settings.model_copy(update={"boundary_polygon": poly})


def test_boundary_outside_vietnam_keeps_track_and_drops_bad_fix(berlin_settings: Settings) -> None:
    track = [(13.4, 52.5), (13.4, 52.501), (13.4, 52.502)]
    _write_gpx(berlin_settings.gpx_dir / "run.gpx", [(0.0, 0.0), *track])

    segments, _ = process(berlin_settings)

    assert len(segments) == 1
    assert segments[0].num_points == len(track)
    assert segments[0].bbox == pytest.approx((13.4, 52.5, 13.4, 52.502))


def test_track_in_another_country_counts_as_outside_city(berlin_settings: Settings) -> None:
    _write_gpx(berlin_settings.gpx_dir / "hcmc.gpx", [(106.70, 10.800), (106.70, 10.802)])

    segments, summary = process(berlin_settings)

    assert segments == []
    assert summary.segments_dropped_outside_city == 1
    assert summary.segments_dropped_short == 0
