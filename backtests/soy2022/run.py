"""Record one isolated case of the Brazilian drought backtest."""

import argparse
from pathlib import Path

import pandas as pd
import yaml

from provider_simenv.execution import execute_prepared_run, prepare_run

HERE = Path(__file__).parent
DATA = HERE / "data"
DATES = pd.date_range("2020-01-01", "2023-12-31")
CASES = {"reference": 0, "low": 0.25, "drought": 0.5, "high": 0.75}


def parameters():
    """Index the last pre-event crop to the 3-season mean and weight rain."""
    crops = pd.read_csv(DATA / "harvest.csv", index_col="state")
    history = crops[crops.year.between(2019, 2021)]
    baseline = history.groupby("state").production_kt.mean()
    last = history[history.year == 2021].loc["BRASIL", "production_kt"]
    rain = pd.read_csv(DATA / "rain.csv", index_col="state")
    window = rain[rain.month.isin([11, 12, 1, 2])]
    totals = window.groupby("state")[["event_mm", "normal_mm"]].sum()
    deficit = (1 - totals.event_mm / totals.normal_mm).clip(lower=0)
    exposure = pd.Series({"PR": 1, "RS": 1, "SC": 1, "MS": 0.5})
    shock = (
        sum(exposure[s] * deficit[s] * baseline[s] for s in exposure.index)
        / baseline["BRASIL"]
    )
    return round(100 * last / baseline["BRASIL"], 6), {
        case: round(100 * beta * shock, 4) for case, beta in CASES.items()
    }


def simulate(root: Path, case: str):
    base, losses = parameters()
    pdl = yaml.safe_load((HERE / "historical.pdl.yaml").read_text())
    roster = (HERE / "historical.roster.yaml").read_text()
    farm = yaml.safe_load(roster)["economics"]["brazil_farms"]
    impact = pdl["events"][0]["impact"]
    if farm["parameters"]["base_yield"] != base or impact["supply"] != (
        f"-{losses['drought']:.4f}%"
    ):
        raise ValueError("Historical inputs disagree with calibration")
    if case == "reference":
        pdl["events"] = []
        pdl["cascades"][0]["timeline"] = []
    else:
        impact["supply"] = f"-{losses[case]:.4f}%"
    run = prepare_run(
        root / case,
        pdl=yaml.safe_dump(pdl),
        roster=roster,
        no_postgres=True,
        label=case,
    )
    template = run.input_dir / "SimulatorScenarios_template.csv"
    rows = pd.read_csv(template)
    rows["period_num"] = len(DATES)
    rows.to_csv(template, index=False)
    execute_prepared_run(run)
    (root / case / "completed").write_text(run.id)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    simulate(args.root, args.case)
