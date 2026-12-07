# Volume and capacity calibration of the shipped scenario

Inventory for issue #87. It lists every volume and capacity the shipped scenario
(`s1-soja.pdl.yaml` + `s1-soja.roster.yaml`) runs on, where the value is set, which code
reads it, and how well it is backed.

## Status tags

| Tag | Meaning |
|---|---|
| `sourced` | taken directly from a named source |
| `derived` | computed from sourced values; the computation is stated |
| `placeholder` | set by hand to make the chain run; no source |

## Where the values live

The PDL carries no volumes or capacities. Every value below is a Python default in
`topology.py` or `scenario.py`, or a column of the scenario table
(`data/input/SimulatorScenarios.csv`).

The roster `economics` section can already override `base_yield`, `capacity`,
`throughput_capacity`, `storage_capacity` and `transit_steps` per entity
(`economic_config.py`). Calibrated values can go there, each with its tag as a comment,
without a code change.

Each entity is one agent instance (`model.setup`), so a per-agent value is the value of
the whole entity.

## Inventory

Baseline flow: units per tick in the no-shock run after the warm-up tick.

| Parameter | Entities | Current value | Set in | Read by | Baseline flow | Status |
|---|---|---|---|---|---|---|
| `base_yield` | `brazil_farms`, `argentina_farms`, `us_farms` | 100 each | `topology.build_roster` (same literal for every producer) | Farmer agent: harvest = `base_yield` × capacity factor | 100 each | placeholder |
| `size_sigma_*` | producers, EU consumers | 0.0 | `scenario.py`, scenario table | Farmer agent: `base_yield *= size_factor` | – | placeholder (off) |
| `share_santos_port` | `santos_port` vs `paranagua_port` | 0.7 | `scenario.py`, scenario table | `agents/transport.py` route weights (`share_{entity}`) | Santos 70, Paranaguá 30 | placeholder |
| land transport `capacity` | `santos_port`, `paranagua_port`, `rotterdam_port`, `hamburg_port` | 500 each | `topology._TRANSPORT_EXPORT`, `_TRANSPORT_IMPORT` | Transport agent: throughput and order limit | Santos 70, Paranaguá 30, Rotterdam 270, Hamburg 30 | placeholder |
| sea transport `capacity` | four crossings | 1000 each | `topology.SEA_CAPACITY` | Transport agent: throughput and order limit | Santos→Rotterdam 70, Paranaguá→Hamburg 30, Argentina→Rotterdam 100, US Gulf→Rotterdam 100 | placeholder |
| `throughput_capacity` | `eu_oil_mills` | none (unlimited) | agent default | Process agent | 300 in | missing |
| `throughput_capacity` | `feed_mills` | none (unlimited) | agent default | Process agent | 240 in | missing |
| `storage_capacity` | `brazil_wholesaler`, `argentina_wholesaler`, `us_wholesaler` | 2857 each | `scenario.wholesaler_storage_capacity`, scenario table | Trader agent: intake and stock limit | 100 each | placeholder (comment "20 000 t / week" has no source) |
| `conversion_ratio` | `eu_oil_mills` / `feed_mills` | 0.8 / 1.0 | `topology._PROCESSOR`, `_FEED_MFR` | Process agent | 300 → 240 / 240 → 240 | placeholder |
| spare capacity | `argentina_farms`, `us_farms` | not a parameter | computed: `quantity_available` minus deliveries (`agents/base.py`) | spare forwarding and `place_orders` | 0 | missing |
| consumer demand | `poultry_farms`, `pig_farms`, `dairy_farms` | not a parameter | consumers take what arrives | – | 240 in total | missing |
| sea `transit_steps` | four crossings | 60 on `main` (not read there) | `topology._SEA_TRANSPORT` | Transport agent from #86 on | – | set by #86 (17, Santos–Rotterdam sourced); not part of #87 |

## Constraints on the new values

- **Transport capacity is also an order limit.** A transport passes its customers'
  demand upstream through `place_orders(..., limit=capacity)`. A port or crossing capped
  below its baseline flow therefore cuts the orders, not only the throughput. This holds
  until buyers book with suppliers directly (#93).
- **A processor cap below its baseline flow starts the model out of balance.** The
  warm-up runs on the take rules and does not apply `throughput_capacity`, so a mill with
  cap 250 still starts at 300. Without transit the excess clears in one or two ticks; with
  the transit time of #86 it builds up stock for about 20 ticks and then runs short.
  Today no processor has a cap, so the problem does not occur in the shipped scenario.
- **Spare comes from headroom.** Argentina and the US only have spare if their
  `base_yield` exceeds what is ordered from them in the baseline.
- **Steady state is checked on the code with transit** (after #86 is merged), not on
  the current `main`.

## Open decisions

1. Scale: proportions between links, or absolute tonnes per tick.
2. Calibrated values move from the Python defaults into the roster `economics` section.
3. The definition of done asks that the configurator slider for the export route split
   keeps writing where simenv reads it. No such slider exists: neither the configurator
   nor the simulation API sets `share_santos_port`.
4. Spare for Argentina and the US: derived from `base_yield` headroom, or a separate
   parameter (mechanics change, separate issue).
5. A sourced capacity that binds: keep headroom (utilisation below 100 %), or fix the
   warm-up first.

## Candidate sources

Not yet checked: CONAB / ABIOVE (Brazilian production and exports), ANTAQ
(Santos / Paranaguá split), FEDIOL (EU crushing capacity), Eurostat (EU soybean meal
imports).
