"""CLI: each step's guard rails, and the filter -> name -> extract hand-over."""

from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from gpx_osm_missing_paths import cli, osm_extractor
from gpx_osm_missing_paths.config import Settings
from gpx_osm_missing_paths.models import Cluster, load_clusters_state, save_clusters_state

runner = CliRunner()


@pytest.fixture(autouse=True)
def _use_test_settings(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "get_settings", lambda: settings)


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("process", "No .gpx files found"),
        ("cluster", "gpx-osm process"),
        ("filter-missing", "gpx-osm cluster"),
        ("name", "gpx-osm filter-missing"),
        ("extract", "gpx-osm name"),
        ("triage", "gpx-osm name"),
    ],
)
def test_step_without_input_fails_with_hint(command: str, message: str) -> None:
    result = runner.invoke(cli.app, [command])
    assert result.exit_code == 1
    assert message in " ".join(result.output.split())


def test_fetch_gpx_rejects_partial_location_filter() -> None:
    result = runner.invoke(cli.app, ["fetch-gpx", "--lat", "10.8"])
    assert result.exit_code == 1
    assert "must be given together" in result.output


def test_only_missing_cluster_reaches_a_bundle(
    settings: Settings, make_cluster: Callable[..., Cluster], monkeypatch: pytest.MonkeyPatch
) -> None:
    state_path = settings.output_dir / cli.CLUSTERS_STATE_NAME
    save_clusters_state(
        state_path,
        [
            make_cluster("covered", 106.7000),
            make_cluster("missing", 106.7200),
            make_cluster("few", 106.7300, traces=1),
        ],
    )

    # Stands in for the osmium command-line tool, which CI does not install.
    def write_extract(_pbf: Path, _bbox: tuple[float, ...], out_path: Path) -> None:
        out_path.write_text("<osm/>", encoding="utf-8")

    monkeypatch.setattr(osm_extractor, "_write_osm_extract", write_extract)

    for command in ("filter-missing", "name", "extract"):
        result = runner.invoke(cli.app, [command])
        assert result.exit_code == 0, result.output

    assert [c.is_missing for c in load_clusters_state(state_path)] == [False, True, False]
    bundles = list(settings.clusters_dir.iterdir())
    assert [b.name for b in bundles] == ["footpath_near_ca_phe_do"]
    assert (bundles[0] / "cluster_meta.json").is_file()
