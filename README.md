# provider-simenv

Agent-based supply chain simulation for the **PROVIDER** research project (BMBF-funded, OFFIS e.V.).

Models the global soya supply chain from Brazil, Argentina, and US farms through wholesalers,
sea transport, EU processors, and feed manufacturers to EU livestock farms. A PDL YAML
describes entities, stages, and shock events; a roster sidecar next to it declares
archetypes, added trading entities/edges, economic overrides and which PDL
entities are not modelled. The roster builder wires those declared actors. The
model applies those shocks (drought,
port capacity, input prices) and records price and sourcing behaviour across the chain.

Built on [Melodie](https://github.com/ABM4ALL/Melodie) (Python ABM framework).

For contribution workflow and verification requirements, see the
[repository agent guidelines](AGENTS.md).
For dependency branches and the environment-migration change inventory, see
[published source locations](docs/source-locations.md).

### Recorded-run playback

Run `docker compose -f compose.playback.yml up --build -d`, then open
http://localhost:8080 to submit simulations and select completed runs for
on-demand database playback. This stack includes separate browser-accessible
simulation and playback APIs plus internal PostgreSQL. See
[Database playback](docs/playback.md) for setup, data fidelity and verification.

After completion, **View results** opens the submitted run's scenario 1 directly.
The **Disturbance impact** panel explains green/amber/red/gray component status,
the strongest contributing metric, and the selected reference condition. Recorded
mode defaults to a disruption-free reference, reusing compatible recorded results
or submitting a separate empty-events experiment from the frontend when needed.
It waits for playable reference data before comparison, revealing day-0 effects.
The workshop cascade is currently locked to soy; API jobs still execute only the
single scenario submitted. Scenario-start comparison remains explicit. See the
[workshop status rules](docs/playback.md#workshop-status-and-references).

Compact **− / +** controls select **0.25×, 0.5×, 1×, 2× or 4×** playback speed
(default **1×**, nominal interval **60 ms / speed**) without changing play/pause.
Speed survives run/scenario changes for the page session; reload resets it.
**Previous / Next simulation step** always pause, including at boundaries or while
buffering. Repeated clicks adjust the pending target and clamp to the recorded
range; autoplay still wraps from the last step to the first. See
[playback controls](docs/playback.md#playback-controls).

The globe preserves all ports, markers and route geometry. Every connection uses
its **immediate source component's status**: a sea arc leaving Santos uses Santos,
including its newly recorded local transport metrics. The temporary grain-originator
color override has been removed. Land and sea transport now record output available,
asking price, utilization, nominal capacity, shock-adjusted effective capacity and
participation. Derived sea agents remain raw recorded agents without separate map
nodes; they do not supply the collapsed ocean arc's color. Historical missing port
recordings remain unavailable/gray: **a new run is needed**, not just a reload or
re-export.
See [connection rules](docs/playback.md#connections-and-workshop-results).

Transport status distinguishes **capacity impairment** from throughput loss.
Effective-capacity/output decreases and price increases use relative reference
comparisons; utilization uses absolute 80%/95% amber/red thresholds. An 80% Santos
capacity reduction leaves 100 of its nominal 500 units, still above the default
Brazil route offer of 70 (42 during the illustrated drought), so output need not
fall even when capacity status is severe. See the
[model investigation and positive control](docs/economic-models.md#santos-capacity-investigation-issue-84)
for the binding-capacity example and model limitations.

Playback uses coordinated left controls, a center timeline, and a right
configurator when at least 1160 CSS pixels of application width are available.
The configurator is 320px wide through 1500px of available application width
and 420px above that, giving the flexible center 100px more room on medium screens.
The left sidebar stays 300px wide and the center retains its 360px minimum.
The 1160px page-flow threshold remains conservative despite the smaller medium layout budget.
Both side panels start 24px from the application top, beside a normal-flow center
header with **Restart tutorial** beside the title, aligned to the header's right
edge at the configurator gutter. Narrow or very short layouts
use scrollable page flow, with that header before the controls. Network indicator cards
start collapsed when the viewport is at most 1500px wide **or** 800px high.
**Show indicators / Hide indicators** frees globe space without changing playback.
Until you choose, the default follows resizing; an explicit choice lasts for the
page session across resizing and run/scenario changes. The tutorial temporarily
reveals the cards at its last step, then restores the underlying choice/default.
See [responsive layout and matched review captures](docs/playback.md#responsive-playback-layout).

### Interactive tutorial

On a first visit, an eleven-step tutorial highlights scenario editing, execution,
recorded-run selection, time navigation, speed, manual stepping and impact
inspection. **English** and **Deutsch** inside the popup switch all guidance,
including speed and stepping, and remember your language;
this does not translate the whole interface. Navigate freely with **Back/Next**:
the tour never edits inputs or submits a simulation. On step 3, explicitly clicking
**Run simulation** advances to step 4 once the job is accepted, even while queued.
On step 4, **View results** advances to step 5 only after successfully opening that
job's scenario 1. Errors leave the step unchanged; pending actions cannot advance
an old step after manual navigation, restart or close. **Close for session** (or
Escape) dismisses it until reload; unfinished tours restart from the beginning.
**Finish** remembers completion in this browser for this site, while the top
**Restart tutorial** button starts again with the remembered language. If browser
storage is blocked, the tour still works for the current page session but cannot
remember completion or language after reload.
Step entry focuses a static tutorial heading without a textbox-like outline;
buttons retain visible keyboard focus.

Viewing your own run requires recorded playback. See [tutorial controls, keyboard
access and review screenshots](docs/playback.md#interactive-tutorial), and the
[browser checks](web/README.md#testing).

### Run a configured scenario from the dashboard

The globe frontend's **PDL configurator** supports **Run simulation**: adjust
sliders/switches, then submit the generated PDL and roster to the simulation API
and follow live run status/progress. This requires the
[simulation API](docs/api.md) and a reachable PostgreSQL database. See [frontend execution and routing instructions](web/README.md#scenario-configurator-and-execution)
for setup, monitoring recovery, and viewing completed results.

---

## Project Structure

```
simenv/
├── pyproject.toml
├── web/                          ← globe frontend (see web/README.md)
└── src/
    └── provider_simenv/
        ├── main.py               ← entry point
        ├── model.py              ← simulation orchestrator
        ├── scenario.py           ← engine parameters (costs, margins, sigmas)
        ├── topology.py           ← PDL + roster → agent lists and flow graph
        ├── environment.py        ← global state + price aggregation
        ├── pdl_loader.py         ← PDL YAML → events / entities
        ├── data_collector.py     ← Melodie output registration
        ├── tick_writer.py        ← per-tick PostgreSQL writer
        ├── db_schema.py          ← PostgreSQL tables, views and metric catalogue
        ├── db_config.py          ← PostgreSQL connection config
        ├── export_bundle.py      ← offline export of a run (PostgreSQL or CSV) to JSON
        ├── scenarios/
        │   ├── s1-soja.pdl.yaml
        │   └── s1-soja.roster.yaml
        ├── agents/
        │   ├── farmer.py         ← producer + consumer framework adapter
        │   ├── trader.py         ← wholesaler + feed-trader adapter
        │   ├── transport.py      ← land + sea transport adapter
        │   └── process.py        ← processor + feed-manufacturer adapter
        └── data/
            ├── input/
            │   ├── SimulatorScenarios.csv            ← working copy Melodie reads
            │   └── SimulatorScenarios_template.csv   ← edit this; every run copies it
            └── output/                               ← generated at runtime
                ├── runs.json                         ← run index and status
                └── <run-id>/
                    └── Result_Simulator_*.csv
```

---

## Dependencies

**Python:** 3.10 or higher

**Required:**

```
Melodie>=0.6.0
pandas
numpy
pyyaml
provider-agents (Git dependency, main branch)
```

**PostgreSQL output (the `db` extra):**

```
sqlalchemy
psycopg2-binary
```

A run writes to PostgreSQL by default. If these packages are missing or the database is
unreachable, the run fails with an error rather than finishing without its data. Pass
`--no-postgres` to run with CSV output only.

### Install

```bash
# Create and activate a virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Install core dependencies (run in project root)
pip install .

# Optional: Install all packages needed for development (run in project root)
pip install '.[dev]'

# This should ususally be done in editable mode for development purposes:
pip install -e '.[dev]'

# Install with PostgreSQL support, needed unless you run with --no-postgres (run in project root)
pip install '.[db]'
```

---

## Agent implementations

For research, scientific citations, economic equations, validated sidecar
settings and model limitations, see [Economic models](docs/economic-models.md).
Processing supports configurable input throughput distinct from yield and
records offered, processed and unused input. Cost shares allow selective
input-price exposure; default shares retain illustrative legacy assumptions.

Decision logic and versioned `AgentSpec` setup/step schemas live in
[provider-agents](https://github.com/PROVIDER-Project/provider-agents).
The classes in `provider_simenv.agents` are Melodie adapters: they gather
upstream state, peer membership, graph metadata and resolved PDL effects,
then apply the standalone agents' returned state changes. Transport
admission returns keyed upstream updates, which the adapter applies to
the original source agents in the same simulation step. Agent state
remains visible to Melodie's collectors through wrapper attributes.

The runtime dependency always targets the agents repository's **main** branch.
For uv installations, run `uv sync --extra dev` (or select the extras you need).
The project's `upgrade-package` setting makes every sync fetch current main,
rather than reuse the historical revision recorded in `uv.lock`. Do not use
`--frozen` or `--locked` when installing the moving agent dependency.
For an existing pip environment, refresh the agents explicitly:

```bash
pip install --upgrade 'provider-agents @ git+https://github.com/PROVIDER-Project/provider-agents.git@main'
```

Git is required; the agents repository is public and needs no GitHub token
or authentication. Cross-repository changes must merge in provider-agents
first before a main-only installation can use them.

To develop against unmerged agent changes, install a local checkout into
the simulation environment **after** installing/syncing simenv:

```bash
git clone https://github.com/PROVIDER-Project/provider-agents.git ../provider-agents
# Check out the agent implementation branch in that checkout.
uv pip install --python .venv/bin/python --no-deps -e ../provider-agents
python -m pytest tests/test_agent_adapters.py tests/test_transport_routing.py tests/test_feed_allocation.py
```

`pip install --no-deps -e ../provider-agents` is equivalent in an activated
environment. This override is local: do not change the committed dependency
to a development branch, commit, or local path. A later `uv sync` can replace
the override with main; reinstall the local checkout when needed.

## Running the Simulation

To submit simulations over HTTP and monitor live progress, see the
[Simulation API guide](docs/api.md). Its single-service Docker Compose
setup starts with:

```bash
docker compose -f compose.api.yml up --build -d
```

All Python-service Compose builds disable the build cache so each build installs
current agent main. Direct `docker build` commands must likewise use `--no-cache`.
No GitHub token or build secret is required.
API jobs record to PostgreSQL: the API container needs
`PROVIDER_SIMENV_POSTGRES_URL` set to a reachable database.

After `pip install -e .`, from the **repository root**:

```bash
# Windows: the scenario summary prints characters that fail on cp1252
# $env:PYTHONIOENCODING="utf-8"

# All rows in SimulatorScenarios.csv (no PDL events)
python -m provider_simenv.main

# Shocks and roster from the shipped soja PDL
python -m provider_simenv.main --pdl src/provider_simenv/scenarios/s1-soja.pdl.yaml
```

Alternatively, from the package directory (what the Docker image does):

```bash
cd src/provider_simenv
python main.py --pdl scenarios/s1-soja.pdl.yaml
```

Every run copies `SimulatorScenarios_template.csv` onto `SimulatorScenarios.csv` first.
With `--pdl`, the live CSV is then rewritten to two rows: baseline (`id=0`) and one PDL
scenario (`id=1`). Shock magnitudes and timing come from PDL events at runtime, not from
CSV columns.

Each invocation writes its output into `data/output/<run-id>/`. The adjacent
`data/output/runs.json` records each run's status and input metadata.

**What runs automatically:**

1. Simulation loop — each CSV row, `period_num` steps (default 365)
2. Per-tick PostgreSQL writes via `tick_writer.py`. An unreachable database or a failed write
   fails the run; `--no-postgres` runs without the database

### Export a run to JSON for offline analysis

The globe frontend needs no export step: it plays recorded runs through the playback
API. The exporter writes one run to a JSON file for analysis outside the app.

```bash
# Export the newest completed run from PostgreSQL
python -m provider_simenv.export_bundle --scenario 1 --output exports/latest.json

# Export one recorded run by id
python -m provider_simenv.export_bundle --scenario 1 --run 20260913T113537Z-f2b03f8b \
  --output exports/20260913T113537Z-f2b03f8b.json

# Export from the run's CSV files instead
python -m provider_simenv.export_bundle --scenario 1 --source csv --output exports/latest.json
```

The exporter reads PostgreSQL by default. Without `--run` it takes the newest completed run
in `sim_run`. The `--pdl` file (default `s1-soja.pdl.yaml`) must be the file the run was made
with, and so must the roster sidecar beside it. The exporter checks both hashes and refuses
a mismatch, including a sidecar that was added or removed since the run. Runs started without
`--pdl` record no PDL and can only be exported with `--source csv`.

`--source csv` reads the run's CSV files instead and resolves runs through
`data/output/runs.json`; both sources give the same bundle. `--input DIR` reads a CSV
directory directly and needs `--source csv`. `--output FILE` sets the target; without it
the exporter writes `data/output/bundle.json` beside the run output. Do not write it into
`web/public/`: Vite would copy it into every build, and `npm run test:playback` fails while
`web/public/bundle.json` exists.

---

## Scenarios

`data/input/SimulatorScenarios.csv` is the working table Melodie reads. Change the
**template**, not the live file — every run overwrites the live copy from the template.

Each row is one run. Columns are engine parameters (routing, size sigmas, storage, length).
Agent counts are not CSV columns — the roster derives one agent per PDL entity.

Shocks are not CSV columns. Pass `--pdl`; `EventTracker` applies drought, capacity, and
input-price events from the YAML. The shipped files are `scenarios/s1-soja.pdl.yaml` and
`scenarios/s1-soja.roster.yaml` beside it (archetype declarations and not-modelled
exclusions, wired trading entities/edges and optional economic parameters).

| Parameter | Effect |
|---|---|
| `share_santos_port` | Explicit weight for the Santos route; unspecified route weights are resolved per origin |
| `size_sigma_brazil_farms` | Log-normal farm-size spread (`0` = identical farms) |
| `wholesaler_storage_capacity` | Max tonnes a wholesaler can hold per step (default 2857 t/day) |
| `period_num` | Number of simulation steps (default 365) |

---

## Run in docker container

The simulation can also be run in a docker container.
First, build the container. In the repo root run

```bash
docker build --no-cache -t provider-simenv .
```

Then you can run the simulation in the container with

```bash
docker run --rm -v <path to pdl file directory>:/scenarios provider-simenv --pdl /scenarios/<pdl filename>
```

You can also configure a PostgreSQL interface for data storage (see next chapter) with

```bash
docker run --rm -v <path to pdl file directory>:/scenarios provider-simenv --pdl /scenarios/<pdl filename> --postgres-url <PostgreSQL URL string>
```

If the PDL has a roster sidecar, mount the directory that contains both files
(`s1-soja.pdl.yaml` and `s1-soja.roster.yaml`).

---

## PostgreSQL Setup

Every run writes its results to PostgreSQL by default, one step at a time, so a run can be
queried while it is still running. The playback API and the offline exporter read it from there. To run
without a database, pass `--no-postgres`: the run then writes CSV output only, and its bundle
must be exported with `--source csv`.

### Start a local instance with Docker

```bash
docker run --name provider-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_USER=postgres -e POSTGRES_DB=provider_simenv -p 5432:5432 -d postgres:16
```

These credentials match the defaults in `db_config.py`. No further configuration needed.

To persist data across container restarts, add a volume:

```bash
docker run --name provider-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_USER=postgres -e POSTGRES_DB=provider_simenv -p 5432:5432 -v pgdata:/var/lib/postgresql/data -d postgres:16
```

### Connection defaults (`db_config.py`)

| Field | Default |
|---|---|
| host | `localhost` |
| port | `5432` |
| dbname | `provider_simenv` |
| user | `postgres` |
| password | `postgres` |

Override with the environment variables `PROVIDER_SIMENV_PG_HOST`, `_PORT`, `_DB`, `_USER`
and `_PASSWORD`, or with one URL in `PROVIDER_SIMENV_POSTGRES_URL` (the simulation also
accepts it as `--postgres-url`).

### Tables and views

The schema is fixed and does not depend on the PDL: a different PDL adds rows, never tables,
columns or views. Nothing drops a table, so every run's rows stay, keyed by its run id.

| Object | One row per |
|---|---|
| `sim_run` | simulation run, mirroring its `runs.json` entry |
| `sim_agent` | recorded agent in a run, including the environment |
| `sim_metric` | kind of measurement, with its unit |
| `sim_tick` | measured value |
| `sim_tick_readable` (view) | measured value, with names instead of keys |
| `sim_<role>_view` (views) | agent and period, one column per metric |

Read the views, not the tables. `docs/postgres-schema.md` documents every column, unit and
view, and which of them an external consumer may rely on.

### Verify data after a run

```sql
-- Newest runs and their status
SELECT run_id, status, started_at, finished_at FROM sim_run ORDER BY run_id DESC LIMIT 5;

-- Values per scenario for one run
SELECT id_scenario, COUNT(*)
FROM sim_tick_readable
WHERE run_id = '<run id>'
GROUP BY id_scenario
ORDER BY id_scenario;
```

---

## docker-compose

You can also run a docker compose that sets up a PostgreSQL database and links it to the simulation container.
Using our helper script, everything is configured automatically.
Just run

```bash
./compose-up.sh <path to pdl file> --build
```
from the repository root. This builds the database container, if it's not already up and runs a simulation of the specified pdl file. You can run different configurations by simply repeating this call with the respective paths.

---

## Output Files

| File | Description |
|---|---|
| `data/output/runs.json` | Run index containing status and provenance metadata |
| `data/output/<run-id>/Result_Simulator_*.csv` | Raw per-agent per-step output for one run |
| PostgreSQL `sim_*` tables and views | The same values for every run, keyed by run id (see PostgreSQL Setup) |
| `data/output/bundle.json` | Default target of the offline export (`python -m provider_simenv.export_bundle`, change it with `--output`); not read by the frontend |

---

## Known Issues / Notes

- **`python main.py` needs the package directory** (`src/provider_simenv/`). After `pip install -e .`, `python -m provider_simenv.main` from the repo root works — `Config` resolves `data/` from the package location, not the cwd.
- **`run_stepwise()`** in `model.py` is the designated integration hook for external control (e.g. palaestrAI). It yields a state dict `{step, shock_scale, soy_price, feed_price, ...}` after every simulation step. It records to PostgreSQL only when the caller has opened the run, as `execution.py` does for every CLI and API run.

---

## Project

PROVIDER — AI-based supply chain resilience simulation
OFFIS e.V. – Institut für Informatik, Oldenburg
BMBF-funded
