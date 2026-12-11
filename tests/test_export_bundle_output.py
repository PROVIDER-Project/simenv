"""The offline export lands beside the run output, not in the web build."""

from pathlib import Path

from provider_simenv import export_bundle

REPO = Path(__file__).resolve().parents[1]


def test_default_output_stays_out_of_the_frontend():
    target = Path(export_bundle.DEFAULT_OUTPUT).resolve()
    assert target.name == "bundle.json"
    assert not target.is_relative_to(REPO / "web")
    output = REPO / "src" / "provider_simenv" / "data" / "output"
    assert target.parent == output
