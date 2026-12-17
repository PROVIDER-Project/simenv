"""Rebuild machine-readable observations in a scratch directory."""

import argparse
import hashlib
import json
from importlib import import_module
from pathlib import Path
from urllib.request import urlretrieve
from xml.etree import ElementTree

import pandas as pd

EUROSTAT = "https://ec.europa.eu/eurostat/api/"
JSON_STAT = "dissemination/statistics/1.0/data/"
URLS = {
    "soy.xls": "https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/safras/series-historicas/graos/soja/sojaseriehist.xls",
    "euro": EUROSTAT
    + JSON_STAT
    + "apri_pi_inq?lang=en&geo=EU27_2020&sinceTimePeriod=2020-Q1&untilTimePeriod=2023-Q4",
    "com": EUROSTAT
    + "comext/"
    + JSON_STAT
    + "DS-045409?freq=A&reporter=NL&reporter=DE&partner=BR&product=12019000&product=23040000&flow=1&sinceTimePeriod=2020&untilTimePeriod=2023&indicators=QUANTITY_IN_100KG",
    "ie": "https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/AJA08/CSV/1.0/en",
    "ipampa": "https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/010777437?startPeriod=2020-01&endPeriod=2023-12",
}
RAIN = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/latam/tifs/"
TRADE = "https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/ncm/"
# Guard against truncated transfers and mistaking missing rows for zero.
DIGESTS = {
    2020: "a2f0a398b84874d46ca8040f054c588cabf3afe815422552c5358dfe238625aa",
    2021: "b8842af7f32cef5104eb24ce9c54b84f0815e428657db408bfd025850a76e15b",
    2022: "2d5148d6afb2749a4eb1f11807242d85166d186b4aa82b19b49a9e6c0256f8ea",
    2023: "3bfaeb2751ded80c4387ad2d4964f8fb7e4529c45810777d77a48a466e9c6b36",
}
CENTRES = {
    "PR": (-25, -53),
    "RS": (-28, -53),
    "SC": (-27, -51),
    "MS": (-22, -55),
}


def fetch(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        urlretrieve(url, tmp)
        tmp.replace(path)
    return path


def harvest(path):
    sheets = pd.read_excel(path, sheet_name=None, header=5, index_col=0)
    rows = []
    for year in range(2019, 2024):
        for state in ["BRASIL", *CENTRES]:
            season = f"{year - 1}/{year % 100}"
            values = [
                sheets[key].loc[state, season]
                for key in ("Área", "Produtividade", "Produção")
            ]
            rows.append([year, state, *values])
    return pd.DataFrame(
        rows,
        columns=["year", "state", "area_kha", "yield_kg_ha", "production_kt"],
    )


def rain(cache):
    tifffile = import_module("tifffile")
    rows = []
    for month in (9, 10, 11, 12, 1, 2, 3):
        values = []
        for start in range(2011, 2022):
            name = f"chirps-v3.0.{start + (month < 4)}.{month:02d}.tif"
            grid = tifffile.imread(fetch(cache / name, RAIN + name))
            if grid.shape != (1900, 1720):
                raise ValueError(name)
            boxes = {}
            for state, (lat, lon) in CENTRES.items():
                y, x = (35 - lat) * 20, (lon + 120) * 20
                box = grid[y - 10 : y + 10, x - 10 : x + 10]
                if not (box >= 0).all():
                    raise ValueError(f"Missing pixels in {name}")
                boxes[state] = round(float(box.mean()), 2)
            values.append(boxes)
        for state in CENTRES:
            normal = sum(v[state] for v in values[:-1]) / 10
            rows.append([state, month, round(normal, 3), values[-1][state]])
    return pd.DataFrame(
        rows, columns=["state", "month", "normal_mm", "event_mm"]
    )


def exports(cache):
    rows = []
    for year, digest in DIGESTS.items():
        name = f"EXP_{year}.csv"
        path = fetch(cache / name, TRADE + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Check transfer and vintage of {name}")
        fields = [
            "CO_MES",
            "CO_NCM",
            "CO_PAIS",
            "CO_URF",
            "KG_LIQUIDO",
            "VL_FOB",
        ]
        df = pd.read_csv(path, sep=";", usecols=fields)
        beans = df[df.CO_NCM == 12019000]
        for month in range(1, 13):
            m = beans[beans.CO_MES == month]
            nl, de = m[m.CO_PAIS == 573], m[m.CO_PAIS == 23]
            rows.append(
                [
                    f"{year}-{month:02d}",
                    nl.KG_LIQUIDO.sum(),
                    de.KG_LIQUIDO.sum(),
                    nl[nl.CO_URF == 817800].KG_LIQUIDO.sum(),
                    de[de.CO_URF.isin([917600, 917800])].KG_LIQUIDO.sum(),
                    round(1000 * m.VL_FOB.sum() / m.KG_LIQUIDO.sum(), 2),
                ]
            )
    return pd.DataFrame(
        rows,
        columns=[
            "month",
            "nl_kg",
            "de_kg",
            "santos_nl_kg",
            "paranagua_de_kg",
            "world_fob_usd_t",
        ],
    )


def value(dataset, **filters):
    """JSON-stat sparse array, last dimension varies fastest."""
    index = 0
    for key, size in zip(dataset["id"], dataset["size"], strict=True):
        codes = dataset["dimension"][key]["category"]["index"]
        if size != 1 and key not in filters:
            raise ValueError(key)
        index = index * size + (codes[filters[key]] if key in filters else 0)
    return dataset["value"][str(index)]


def prepare(cache: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    files = {k: fetch(cache / k, url) for k, url in URLS.items()}
    harvest(files["soy.xls"]).to_csv(out / "harvest.csv", index=False)
    eu = json.loads(files["euro"].read_text())
    prices = []
    for q in pd.period_range("2020Q1", "2023Q4", freq="Q"):
        prices.append(
            [
                str(q),
                *(
                    value(
                        eu,
                        am_item=f"AM2062{i}0",
                        unit="I20",
                        p_adj="NI",
                        time=f"{q.year}-Q{q.quarter}",
                    )
                    for i in [0, 2, 3, 4]
                ),
            ]
        )
    pd.DataFrame(
        prices, columns=["quarter", "all", "cattle", "pig", "poultry"]
    ).to_csv(out / "prices.csv", index=False)
    trade = json.loads(files["com"].read_text())
    imports = [
        [
            y,
            *(
                value(trade, reporter=geo, product=code, time=str(y)) / 10
                for geo in ("NL", "DE")
                for code in ("12019000", "23040000")
            ),
        ]
        for y in range(2020, 2024)
    ]
    pd.DataFrame(
        imports,
        columns=[
            "year",
            "nl_beans_t",
            "nl_meal_t",
            "de_beans_t",
            "de_meal_t",
        ],
    ).to_csv(out / "imports.csv", index=False, float_format="%.3f")
    ie = pd.read_csv(files["ie"]).pivot(
        index="Year", columns="C02068V02499", values="VALUE"
    )
    ie.loc[2020:2023, [17, 22, 4]].to_csv(
        out / "ireland.csv",
        index_label="year",
        header=["dairy_eur_t", "layer_eur_t", "meal_eur_t"],
        float_format="%.0f",
    )
    france = ElementTree.parse(files["ipampa"])
    monthly = sorted(
        (o.attrib["TIME_PERIOD"], o.attrib["OBS_VALUE"])
        for o in france.findall(".//Obs")
    )
    if len(monthly) != 48:
        raise ValueError("Incomplete IPAMPA")
    pd.DataFrame(monthly, columns=["month", "fr_index"]).to_csv(
        out / "france.csv", index=False
    )
    exports(cache).to_csv(out / "exports.csv", index=False)
    rain(cache / "rain3").to_csv(out / "rain.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    prepare(args.cache, args.out)
