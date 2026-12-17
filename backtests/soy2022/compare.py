"""Align historical series with the four recorded CSV runs."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from provider_simenv.data_collector import result_table_name

from .run import CASES, DATA, DATES, parameters


def daily(folder: Path, base, loss):
    """This roster has exactly one agent per recorded list."""
    run_id = (folder / "completed").read_text().strip()
    path = folder / run_id / "output" / run_id

    def table(name):
        df = pd.read_csv(path / f"{result_table_name(name)}.csv")
        if not df.period.equals(pd.Series(range(len(DATES)))):
            raise ValueError(f"{name}: expected one row per day in order")
        return df.set_index(DATES)

    env = table("environment")
    trader = table("eu_feed_trader")
    receipts = {
        name: table(f"{name}_farms").feed_received
        for name in ("pig", "poultry", "dairy")
    }
    harvest = table("brazil_farms").quantity_available
    nl = table("sea_transport_santos_port__rotterdam_port").quantity_available
    de = table(
        "sea_transport_paranagua_port__hamburg_port"
    ).quantity_available
    # quantity_available includes any carry. Reject runs where stock
    # accumulates or the two crossings no longer exhaust fresh supply.
    np.testing.assert_allclose(
        env.drought_severity,
        ((DATES >= "2022-01-01") & (DATES < "2023-01-01")) * loss / 100,
    )
    np.testing.assert_allclose(harvest, base * (1 - env.drought_severity))
    np.testing.assert_allclose(nl + de, harvest)
    np.testing.assert_allclose(env.feed_price, trader.unit_price)
    metrics = pd.DataFrame(
        {
            **receipts,
            "feed": env.feed_price,
            "meal": table("eu_oil_mills").unit_price,
            "beans": table("brazil_wholesaler").unit_price,
            "harvest": harvest,
            "nl": nl,
            "de": de,
        }
    )
    # Grouping would silently omit missing days from a price mean or sum.
    if not np.isfinite(metrics).all().all():
        raise ValueError(f"{folder.name}: incomplete daily metrics")
    return metrics


def score(observed, modeled, factor):
    """Signed errors and paired changes in absolute error, in source units."""
    result = modeled.mul(factor)
    result.insert(0, "observed", observed)
    if (
        not result.index.equals(observed.index)
        or not np.isfinite(result).all().all()
    ):
        raise ValueError("Missing or non-finite observations or simulations")
    for case in CASES:
        error = result[case] - observed
        result[f"{case}_error"] = error
        result[f"{case}_gain"] = result.reference_error.abs() - error.abs()
    return result


def compare(runs, data=DATA):
    annual = pd.read_csv(data / "annual.csv", index_col="year").join(
        pd.read_csv(data / "ireland.csv", index_col="year")
    )
    prices = pd.read_csv(data / "prices.csv", index_col="quarter")
    france = pd.read_csv(data / "france.csv", index_col="month")
    exports = pd.read_csv(data / "exports.csv", index_col="month")
    crops = pd.read_csv(data / "harvest.csv")
    harvest = crops[crops.state == "BRASIL"].set_index("year").production_kt
    results = {}

    def series(metric, freq, stat):
        daily = pd.DataFrame({k: runs[k][metric] for k in CASES})
        grouped = daily.groupby(
            pd.DatetimeIndex(daily.index).to_period(freq)
        ).agg(stat)
        grouped.index = grouped.index.astype(str)
        if freq == "Y":
            grouped.index = grouped.index.astype(int)
        return grouped

    def anchored(key, observed, modeled, period):
        factor = observed.loc[period] / modeled.loc[period, "reference"]
        frame = score(observed, modeled, factor)
        for column in ("observed", *CASES):
            frame[f"{column}_pct"] = 100 * (
                frame[column] / frame.at[period, column] - 1
            )
        results[key] = frame

    feed = series("feed", "Q", "mean")
    for category in prices:
        anchored("eu_price_" + category, prices[category], feed, "2021Q3")
    anchored(
        "fr_price", france.fr_index, series("feed", "M", "mean"), "2021-09"
    )

    # Explicit matches prevent silently assigning a new proxy to dairy.
    annual_metrics = {
        "feed": ["pig_gbp_t", "ie_pig_gbp_t", "dairy_eur_t", "layer_eur_t"],
        "meal": ["meal_eur_t"],
        "pig": ["eu_pig_mt", "ie_pig_kt"],
        "poultry": ["eu_poultry_mt", "ie_poultry_kt"],
        "dairy": ["eu_cattle_mt", "ie_cattle_kt", "ie_concentrates_t_cow"],
    }
    for metric, keys in annual_metrics.items():
        stat = "mean" if metric in ("feed", "meal") else "sum"
        model = series(metric, "Y", stat)
        for key in keys:
            obs = annual[key].dropna()
            if 2022 not in obs.index:
                raise ValueError(f"No held-out observation for {key}")
            anchored(key, obs, model.loc[obs.index], 2020)

    anchored(
        "brazil_kt",
        harvest.loc[2020:2023],
        series("harvest", "Y", "sum"),
        2021,
    )
    fob = exports.world_fob_usd_t
    # Compare indexed movements only. The quote and FOB unit value
    # differ in stage, composition and currency.
    anchored(
        "fob_index",
        100 * fob / fob.loc["2021-09"],
        series("beans", "M", "mean"),
        "2021-09",
    )
    routes = {geo: series(geo, "M", "sum") for geo in ("nl", "de")}
    total = routes["nl"] + routes["de"]
    for scope, fields in [
        ("dest", ["nl_kg", "de_kg"]),
        ("port", ["santos_nl_kg", "paranagua_de_kg"]),
    ]:
        obs = exports[fields] / 1000
        # A single pooled expansion preserves the model's fixed split.
        factor = (
            obs.loc[:"2021-09"].sum().sum()
            / total.loc[:"2021-09", "reference"].sum()
        )
        for geo, field in zip(routes, fields, strict=True):
            results[f"{scope}_{geo}_t"] = score(
                obs[field], routes[geo], factor
            )
        results[f"{scope}_total_t"] = score(obs.sum(axis=1), total, factor)
    return results


def report(root):
    base, losses = parameters()
    runs = {k: daily(root / k, base, v) for k, v in losses.items()}
    results = compare(runs)
    pd.concat(runs, names=["case", "date"]).to_csv(root / "daily.csv")
    pd.concat(results, names=["series", "period"]).to_csv(
        root / "comparison.csv", float_format="%.6f"
    )
    summary = {}
    for key, frame in results.items():
        window = frame[frame.index.astype(str).str.startswith("2022")]
        summary[key] = {
            case: window[f"{case}_error"].abs().mean() for case in CASES
        }
    mae = pd.DataFrame.from_dict(summary, orient="index")
    mae["gain"] = mae.reference - mae.drought
    mae.to_csv(root / "mae.csv", float_format="%.6f")
    print(mae.round(3).to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    report(parser.parse_args().root)
