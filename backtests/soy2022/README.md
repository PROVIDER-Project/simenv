# Did the Brazilian drought explain European feed outcomes in 2022?

**Prices rose much more than the model predicts.** The EU compound-feed
purchase index averaged 29.4% above 2021 Q3 in 2022. The drought raised the
model's asking price by 3.4% against a flat reference. **Farm deliveries remain
unverified.** Recorded receipts fell 3.3% against the matched reference.
EU mill output also fell, but Irish dairy farms used more concentrate per cow.

This is a retrospective, conditional experiment for [#101](https://github.com/PROVIDER-Project/simenv/issues/101).
See the [ranked source inventory and preparation steps](sources.md) for the
observations, samples, terms and coverage gaps. The **2022 farm, mill, trade
and harvest outcomes are held out**. Only rainfall and the affected geography
inform the shock. The window and response coefficients are judgment calls
made with knowledge of the historical episode. The results measure historical fit, with hindsight.

## Prices paid and prices quoted

Eurostat nominal farm input indices (2020 = 100). Each series scales the same
daily EU trader quote to its own 2021 Q3 value, the last full quarter before
onset. Model columns are constant throughout 2022. MAE averages absolute
errors over four quarters in index points. Gain is reference MAE minus drought
MAE. Positive gains mean improvement throughout this report.

| Compound feed | 2022 Q1 | Q2 | Q3 | Q4 | Drought | Reference | MAE drought / ref | Gain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 132.62 | 153.88 | 154.42 | 155.48 | 119.17 | 115.25 | 29.93 / 33.85 | 3.92 |
| Pig | 135.36 | 161.19 | 158.57 | 159.14 | 119.56 | 115.63 | 34.00 / 37.94 | 3.93 |
| Poultry | 132.78 | 152.01 | 156.22 | 157.39 | 119.83 | 115.89 | 29.77 / 33.71 | 3.94 |
| Cattle excluding calves | 129.40 | 150.66 | 150.91 | 152.62 | 118.55 | 114.65 | 27.35 / 31.25 | 3.90 |

The upper line shows observed purchase prices. The drought projection
rises slightly in 2022 and the reference remains at 115.25.

```mermaid
xychart-beta
    title "EU compound feed, 2021 Q3 to 2023 Q4"
    x-axis ["21 Q3", "21 Q4", "22 Q1", "22 Q2", "22 Q3", "22 Q4", "23 Q1", "23 Q2", "23 Q3", "23 Q4"]
    y-axis "Index (2020 = 100)" 110 --> 160
    line [115.25, 121.60, 132.62, 153.88, 154.42, 155.48, 152.96, 144.86, 136.42, 132.14]
    line [115.25, 115.25, 119.17, 119.17, 119.17, 119.17, 115.25, 115.25, 115.25, 115.25]
    line [115.25, 115.25, 115.25, 115.25, 115.25, 115.25, 115.25, 115.25, 115.25, 115.25]
```

The mean quarterly increases from 2021 Q3 were 32.8% for pigs, 29.1% for
poultry and 27.3% for cattle. The observed all-feed index was already 121.60
in 2021 Q4. The largest jump came in 2022 Q2, when pig feed peaked.
The other series peaked in Q4. The model steps up in January, has no distinct
peak and resets in January 2023. Actual all-feed prices eased from 152.96
in 2023 Q1 to 132.14 in Q4, still 14.7% above baseline.

France's monthly IPAMPA check tells a similar story. From 112.6 in September
2021 it reached 120.2 in January 2022, 147.8 in November and 147.9 in January
2023 before falling to 131.3 in December 2023. Drought and reference project
116.43 and 112.60 throughout 2022, respectively. Monthly MAE falls from
26.03 to 22.19 points.

### Annual price levels

Annual proxies use a separate 2020 anchor per series. The last two columns
show observed growth since 2020 and the drought projection minus observation.
The reference stays flat and the drought adds 3.4% to every quote.

| Market, currency/t | 2020 | 2021 | 2022 | Drought | Reference | 2023 | Growth | Error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| InterPIG EU pig, GBP | 229.08 | 250.47 | 332.98 | 236.88 | 229.08 | — | +45.4% | −96.10 |
| Ireland pig, GBP | 274.13 | 289.74 | 357.84 | 283.46 | 274.13 | — | +30.5% | −74.38 |
| Ireland dairy nuts, EUR | 291 | 325 | 424 | 300.90 | 291 | 426 | +45.7% | −123.10 |
| Ireland layers' mash, EUR | 364 | 395 | 504 | 376.39 | 364 | — | +38.5% | −127.61 |
| Ireland soybean meal, EUR | 399 | 475 | 572 | 412.58 | 399 | 575 | +43.4% | −159.42 |

The last row uses the oil mill's meal quote, an upstream ingredient.
The sole feed trader's recorded `unit_price` equals the volume-weighted
environment `feed_price` each day. The raw asking prices are 2,630.15
(drought) and 2,543.59 (reference) in model currency/t. No farm invoice or FX
conversion is implied. Each scaled price equals the source's base price times
the model quote divided by its pre-event mean. These are errors after scaling,
not independent validations of raw price levels. InterPIG covers participating
countries. The EU model has one compound feed and no national or species-specific
prices. Cattle is broader than dairy.

## Quantities received and quantity proxies

In 2022 each of the three EU consumer lists records **29,074 t** of
`feed_received` versus **30,063 t** in the reference. These are representative
model agents. No aligned EU series of tonnes received at farms was found.
The closest farm survey measures Irish concentrate use per cow. Mill production
can also serve exports, replenish stocks or feed other animals.

For scale, multiply each proxy's 2020 level by the ratio of corresponding
annual model receipts to 2020 receipts. This assumes a stable represented
market share and, for the per-cow comparison, a fixed herd. It does not turn
production into deliveries. The model totals change by −3.56% (drought) or
−0.27% (reference) from leap year 2020. Errors and gains use each row's units.

| Proxy | 2020 | 2021 | 2022 | Drought | Ref | 2023 | Observed vs 2020 | Error | Gain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Irish dairy use, t/cow | 1.138 | 1.173 | 1.246 | 1.098 | 1.135 | 1.207 | +9.5% | −0.148 | −0.037 |
| EU pig mills, Mt | 51.3 | 52.7 | 49.9 | 49.48 | 51.16 | 47.70 | −2.7% | −0.42 | +0.84 |
| EU poultry mills, Mt | 48.9 | 48.9 | 47.7 | 47.16 | 48.77 | 49.05 | −2.5% | −0.54 | +0.53 |
| EU cattle mills, Mt | 42.4 | 42.3 | 41.7 | 40.89 | 42.28 | 42.08 | −1.7% | −0.81 | −0.22 |
| Irish pig mills, kt | 768 | 781 | 724 | 741 | 766 | 663 | −5.7% | +17 | +25 |
| Irish poultry mills, kt | 651 | 699 | 697 | 628 | 649 | 690 | +7.1% | −69 | −21 |
| Irish cattle mills, kt | 3,120 | 3,350 | 3,515 | 3,009 | 3,111 | 3,466 | +12.7% | −506 | −102 |

The shock improves the EU pig and poultry proxies. It overstates the EU cattle
decline and gets Irish dairy use wrong even in direction. In 2023 EU pig feed
kept falling while poultry recovered. All modeled receipts return to reference.
Annual data cannot resolve shipment timing.

## Upstream diagnosis

### Crop and weather

Conab crop years end in the named harvest year. PR, RS and SC represent
Paraná, Rio Grande do Sul and Santa Catarina. MS is Mato Grosso do Sul.
The [full extract](data/harvest.csv) includes area and yield from 2018/19.
The CHIRPS samples are one-degree boxes, not crop masks or statewide estimates.

| State | Nov–Feb rain vs prior ten seasons | 2020/21 → 2021/22 yield kg/ha | Production Mt |
|---|---:|---:|---:|
| PR | −57.9% | 3,535 → 2,324 | 19.88 → 13.17 |
| RS | −55.0% | 3,433 → 1,641 | 20.79 → 10.43 |
| SC | −38.8% | 3,395 → 2,897 | 2.36 → 2.11 |
| MS | −42.3% | 3,630 → 2,668 | 12.70 → 9.77 |
| Brazil | — | 3,525 → 3,130 | 140.18 → 130.83 |

After a wet October, rainfall fell sharply in November in PR, RS and SC.
December deficits reached 71–88% across all four boxes. January and February
remained below normal, followed by above-normal March rainfall. This matches
the broad timing and geography in the [crop reports](sources.md#brazil-and-weather).
Other regions and planting expansion (39.76 to 41.79 million ha nationally)
partly offset southern losses.

For each state take its mean production in 2018/19–2020/21 divided by mean
Brazilian production over the same seasons. Multiply by the positive fractional
November–February rainfall deficit and by assumed exposure (1 for the southern
states, 0.5 for MS because the reports identify its centre-south). Sum to get
18.6735% weighted exposure. Translate one point of exposure into 0.5 points of
national supply loss, bracketing partial transmission with 0.25 and 0.75.
This heuristic allows for buffering by soil moisture and unaffected acreage.
It has no estimated agronomic elasticity or confidence level.

| 2021/22 Brazil | Supply loss | Production Mt | Signed error Mt | EU quote change | Receipts t/category | EU price MAE | Destination MAE kt/month |
|---|---:|---:|---:|---:|---:|---:|---:|
| Observed | 6.67% vs prior | 130.829 | — | — | unknown | — | — |
| Reference | 0% | 140.179 | +9.351 | 0% | 30,063 | 33.85 | 198.26 |
| Low | 4.6684% | 133.635 | +2.806 | +1.67% | 29,569 | 31.92 | 191.54 |
| Drought | 9.3368% | 127.091 | −3.738 | +3.40% | 29,074 | 29.93 | 184.82 |
| High | 14.0052% | 120.547 | −10.282 | +5.19% | 28,579 | 27.87 | 178.09 |

The central case improves national absolute error by 5.613 Mt but overstates
the contraction. Low fits harvest best. High does worse than persistence on
harvest while still missing most of the price increase. The central case was
not selected by minimising these errors.

### Brazilian beans in trade

MDIC 2022 exports to the Netherlands and Germany in kt, excluding seed.
For each scope fit one multiplier from pooled January 2020–September 2021
observed tonnes divided by recorded crossing tonnes in the reference. Preserve
the fixed 70/30 split. These are separate expansions of a representative flow,
so do not add them to each other or to national harvest.

| Scope | Observed | Drought | Ref | Monthly MAE drought / ref |
|---|---:|---:|---:|---:|
| All Brazilian offices → NL | 1,962.5 | 2,211.8 | 2,439.6 | 153.66 / 160.16 |
| All offices → DE | 0 | 947.9 | 1,045.6 | 78.99 / 87.13 |
| Both destinations | 1,962.5 | 3,159.8 | 3,485.2 | 184.82 / 198.26 |
| Santos office → NL | 0 | 140.5 | 155.0 | 11.71 / 12.92 |
| Paranaguá offices → DE | 0 | 60.2 | 66.4 | 5.02 / 5.54 |

The observed destination total fell from 2.89 Mt in 2021, peaked at 600 kt
in May 2022 and was zero in January, November and December. Drought projects
242–268 kt/month, varying only with month length. The 13.45 kt/month MAE
gain mostly reflects lower flow. The more specific customs-office pairs show
no matching 2022 records. Neither a clearance office nor a destination country
identifies a vessel itinerary. Comext independently reports 1.801 Mt and
0.549 Mt of Brazilian beans imported by NL and DE respectively, plus 1.743
and 1.140 Mt of meal. Origin and declared export destination differ, e.g.
when goods move onward within Europe. Zero direct declarations cannot
establish zero German exposure. Imported meal bypasses the modeled crush.

CEPEA history was inaccessible. As a secondary check, index world-bound
Brazilian bean export unit values in nominal USD/t and the Brazil wholesaler's
quote separately to September 2021 = 100. The observed index dipped to 98.26
in February and peaked at 124.07 in June. The model gives 110.30 all year
versus 100 without drought (monthly MAE 10.92 vs 16.77). FOB composition,
exchange rates and contracts limit interpretation as a cash price.

## Interpretation and replication

The paired differences isolate the imposed shock **inside this model**.
[Eurostat](https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20230112-1)
also identifies the invasion of Ukraine, energy costs and European drought.
Grain prices, forage scarcity and herd changes can affect ration costs and
demand independently. Fixed routing, a single-input recipe, identical
baseline orders across categories and no ocean transit delay constrain this
experiment. Orders and stock can carry over, but here no extra Brazilian
supply accumulates. The immediate price reset is imposed by the calendar.

Run from the repository root in an activated Python environment. The committed
observations suffice offline after installation. No database or web service
is needed. Use a fresh output directory for each experiment.

```bash
pip install -e '.[dev]'
out=$(mktemp -d)
for case in reference low drought high; do
  python -m backtests.soy2022.run "$out" "$case" || exit 1
done
python -m backtests.soy2022.compare "$out"
```

Tested with Python 3.12.12, Melodie 1.1.1, pandas 3.0.2 and
[provider-agents 27f6036](https://github.com/PROVIDER-Project/provider-agents/commit/27f60364b8a081f4c8be675e265c49eae5e205c9).
The normal install follows main. To recreate this dependency snapshot after
installation use `pip install --no-deps 'provider-agents @ git+https://github.com/PROVIDER-Project/provider-agents.git@27f60364b8a081f4c8be675e265c49eae5e205c9'`.

* [Historical PDL v1](historical.pdl.yaml) retains the entities and chains
  from [s1-soja](../../src/provider_simenv/scenarios/s1-soja.pdl.yaml).
  Only the evidenced Brazilian drought remains. Export reductions and price
  spikes are outcomes. No matched evidence sets the workshop's other timing
  or magnitudes for congestion, substitutions, reserve releases or energy.
  The reference removes the event and timeline. Sensitivities vary supply alone.
* The [roster](historical.roster.yaml) changes only the Brazilian base yield.
  Set it to 100 × last pre-event crop / three-season mean = 108.871151
  model t/day. Scale annual producer output to the 2020/21 harvest. Other
  economics remain illustrative. All runs copy template row 0, seed 42, zero
  farm size dispersion, one replication, 1,461 days. Period 0 is 2020-01-01.
  The weather window informs crop severity. Periods 731–1095 spread the
  affected crop evenly across 2022. Period 1096 starts the recovery check.
  This assumes full-year availability changes and uses weather through
  February, so January projections involve hindsight.
* Each case directory contains private inputs and Melodie CSV recordings.
  The comparison reads the run ID in each `completed` file. It checks day
  coverage, severity, trader price equality and fresh harvest against
  `quantity_available` and both sea crossings. It writes `daily.csv`
  (raw metrics), `comparison.csv` (period levels, signed errors, gains and
  anchored percentage changes) and `mae.csv` (2022 absolute errors averaged
  over source periods). Daily prices use arithmetic means, flows use sums.
  Annual observations stay annual. No interpolation or filling of missing prices.
