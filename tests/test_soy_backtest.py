"""Contract checks for the offline 2021/22 historical experiment."""

from math import isclose
from pathlib import Path

import pandas as pd
import yaml


def experiment(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from backtests.soy2022 import compare, run

    return run, compare


def test_supply_fit_excludes_held_out_harvest(tmp_path, monkeypatch):
    run, _ = experiment(monkeypatch)
    base, losses = run.parameters()
    assert isclose(base, 108.871151)
    assert losses == {
        "reference": 0,
        "low": 4.6684,
        "drought": 9.3368,
        "high": 14.0052,
    }
    for name in ("harvest.csv", "rain.csv"):
        (tmp_path / name).write_bytes((run.DATA / name).read_bytes())
    crops = pd.read_csv(tmp_path / "harvest.csv")
    crops.loc[crops.year >= 2022, "production_kt"] = 0
    crops.to_csv(tmp_path / "harvest.csv", index=False)
    monkeypatch.setattr(run, "DATA", tmp_path)
    assert run.parameters() == (base, losses)


def test_paired_recordings_across_year_boundary(tmp_path, monkeypatch):
    run, compare = experiment(monkeypatch)
    # Exercise the actual pipeline over two days on either side of onset.
    dates = pd.date_range("2021-12-30", periods=4)
    for module in (run, compare):
        monkeypatch.setattr(module, "DATES", dates)
    pdl = (run.HERE / "historical.pdl.yaml").read_text()
    assert yaml.safe_load(pdl)["cascades"][0]["timeline"][0]["at"] == "731d"
    (tmp_path / "historical.pdl.yaml").write_text(pdl.replace("731d", "2d"))
    roster = "historical.roster.yaml"
    (tmp_path / roster).write_bytes((run.HERE / roster).read_bytes())
    monkeypatch.setattr(run, "HERE", tmp_path)
    base, losses = run.parameters()
    cases = {}
    for case in ("reference", "drought"):
        run.simulate(tmp_path, case)
        cases[case] = compare.daily(tmp_path / case, base, losses[case])
    ref, shock = cases.values()
    pd.testing.assert_frame_equal(ref.iloc[:2], shock.iloc[:2])
    assert (shock.feed.iloc[2:] > ref.feed.iloc[2:]).all()
    for name in ("pig", "poultry", "dairy"):
        assert (shock[name].iloc[2:] < ref[name].iloc[2:]).all()


def test_scaling_uses_pre_event_periods_and_preserves_routes(monkeypatch):
    run, compare = experiment(monkeypatch)
    daily = pd.DataFrame(
        1.0,
        index=run.DATES,
        columns=[
            "feed",
            "meal",
            "harvest",
            "pig",
            "poultry",
            "dairy",
            "beans",
            "nl",
            "de",
        ],
    )
    daily["nl"] = 7.0
    daily["de"] = 3.0
    runs = {k: daily.copy() for k in run.CASES}
    runs["drought"].loc["2022", "feed"] = 1.1
    runs["drought"].loc["2022", "pig"] = 0.9
    result = compare.compare(runs)
    prices = result["eu_price_all"].loc["2022Q4"]
    assert isclose(prices.drought, 115.25 * 1.1)
    assert isclose(prices.drought_error, 115.25 * 1.1 - 155.48)
    assert isclose(prices.drought_pct, 10)
    assert isclose(prices.drought_gain, 11.525)
    assert isclose(
        result["eu_pig_mt"].loc[2022, "drought"], 51.3 * 365 / 366 * 0.9
    )
    assert isclose(
        result["eu_cattle_mt"].loc[2022, "drought"], 42.4 * 365 / 366
    )
    assert 2023 not in result["layer_eur_t"].index
    nl = result["dest_nl_t"].loc["2022-05"]
    de = result["dest_de_t"].loc["2022-05"]
    assert isclose(nl.observed, 600171.627)
    assert de.observed == 0
    assert isclose(nl.drought / de.drought, 7 / 3)
