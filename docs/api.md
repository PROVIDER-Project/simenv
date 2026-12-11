# Simulation API

The API accepts PDL YAML, queues a simulation, and exposes its lifecycle,
live progress, and logs. Each job executes only the submitted PDL scenario
(scenario 1) in an isolated subprocess. It does not record scenario 0; workshop
comparison reuses a compatible recorded baseline or the frontend explicitly
submits a separate empty-events job. That job also records only scenario 1;
the service never adds a baseline job or experiment automatically.
A single worker executes
jobs in submission order while the HTTP service remains responsive.

**Job ID and simulation run ID are the same.** Simulation preparation
generates and reserves the ID before submission is acknowledged. Clients
cannot supply it. The ID returned by submission is used for polling,
the simulation run registry, and the CSV output directory.

## Run with Docker Compose

From the repository root:

```bash
docker compose -f compose.api.yml up --build -d
curl http://localhost:8000/health
```

This Compose file contains only the API service. The image runs as a
non-root user and installs third-party Python dependencies from `uv.lock`
with frozen versions and package hash verification. `provider-agents` is
excluded from that export and installed separately from the latest **main**,
never from the lock's recorded commit. Compose disables build caching so each
build fetches main again. Update the lock deliberately for other dependencies.

The agents repository is public: builds need no GitHub token or build secret.
Git and CA certificates are installed in the Python images for the HTTPS clone.
Inputs, metadata, logs, and results are stored in the named
`simenv_api_data` volume mounted at `/data`. To use another host port:

```bash
SIMENV_API_PORT=8080 docker compose -f compose.api.yml up --build -d
```

Stop the service with:

```bash
docker compose -f compose.api.yml down
```

The data volume survives `down`. `down --volumes` deletes the volume and
its recorded jobs. On restart, completed and failed jobs remain inspectable,
previously queued jobs resume, and interrupted running jobs are marked
failed with their last progress retained. They are not automatically retried.

## PostgreSQL

Every job writes its results to PostgreSQL under its API ID (the `sim_run`
row), step by step. A job whose database is unreachable fails rather than
finishing without its data. The database is external: the Compose file
contains only the API, so point it at a database with
`PROVIDER_SIMENV_POSTGRES_URL`:

```bash
PROVIDER_SIMENV_POSTGRES_URL=postgresql://postgres:postgres@host.docker.internal:5432/provider_simenv \
  docker compose -f compose.api.yml up --build -d
```

Inside the container, `localhost` is the container itself; a database on the
host machine is reached as `host.docker.internal`. Docker Desktop provides that
name; on Linux, add it with `--add-host=host.docker.internal:host-gateway`.

## Run the Docker image directly

```bash
docker build --no-cache \
  -f Dockerfile.api -t provider-simenv-api .
docker volume create simenv_api_data
docker run --rm --name simenv-api -p 8000:8000 \
  -e PROVIDER_SIMENV_POSTGRES_URL=postgresql://postgres:postgres@host.docker.internal:5432/provider_simenv \
  -v simenv_api_data:/data provider-simenv-api
```

Docker is the deployment target. For local testing, build the same image
with Podman's Docker format so the image health check is retained:

```bash
podman build --format docker --no-cache \
  -f Dockerfile.api -t provider-simenv-api:latest .
podman-compose -f compose.api.yml up -d --no-build
```

`podman compose` with a Compose provider can also launch this configuration.

## Run locally without a container

Python 3.10 or newer is required. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[api,db]'
SIMENV_API_DATA_DIR=./data/api \
  uvicorn provider_simenv.api.app:app --host 127.0.0.1 --port 8000 --workers 1
```

On Windows, activate with `.venv\Scripts\activate` and set the environment
variable using your shell's syntax. The default local data directory is
`./data/api`, relative to the server's working directory. Without
`PROVIDER_SIMENV_POSTGRES_URL`, jobs connect to the local database described
under "PostgreSQL Setup" in the repository README.

Use one Uvicorn worker and one service instance per data directory. Each
instance runs at most one simulation at a time; additional jobs are queued.

### Inactivity timeout

`SIMENV_API_JOB_TIMEOUT` sets the maximum seconds **without advancing
simulation progress**, not a maximum total run duration. The default is
300 seconds; overrides must be positive finite numbers. The timer starts
when the worker launches and resets when a valid progress update advances
a simulation step or scenario. Logs, polling, invalid snapshots, and
rewriting unchanged progress do not reset it. Startup and each individual
step must therefore finish within the configured interval.

For example, allow up to ten minutes between updates with Compose:

```bash
SIMENV_API_JOB_TIMEOUT=600 docker compose -f compose.api.yml up --build -d
```

For a direct container run, pass `-e SIMENV_API_JOB_TIMEOUT=600`; locally,
set the environment variable before starting Uvicorn. Invalid values fail
service startup. On timeout the worker is terminated and reaped, the job
is marked `failed` with a "timed out ... without progress" error and its
last progress retained, and the next queued job can run. Termination may
take up to ten additional seconds if the worker needs to be killed.

Interactive API documentation is available at
<http://localhost:8000/docs>, with OpenAPI at `/openapi.json`.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/simulations` | Submit PDL and return a queued job (202) |
| GET | `/simulations` | List all jobs, newest first |
| GET | `/simulations/running` | List only actively executing jobs with live progress |
| GET | `/simulations/{id}` | Inspect lifecycle, progress, and errors |
| GET | `/simulations/{id}/logs` | Read a bounded log chunk |
| GET | `/health` | 200 when the queue controller is healthy, otherwise 503 |

Both list endpoints accept `limit` (default 50, range 1–100) and `offset`
(default 0, nonnegative). Responses are `{ "items": [...], "total": N }`.
The running endpoint excludes queued, completed, and failed jobs. With the
single worker it normally returns zero or one item.

### Submit PDL

The JSON request body contains:

| Field | Type | Meaning |
|---|---|---|
| `pdl` | string, required | Full PDL document as YAML text |
| `roster` | string or null | Optional companion roster document as YAML text |
| `cascade` | string or null | Cascade ID; omitted/null selects the first cascade |
| `label` | string or null | Human-readable run label |

The response is a job representation and includes a `Location` header
pointing to `/simulations/{id}`. Invalid YAML, unsupported roster declarations,
invalid topology, or unknown cascade IDs return 422 with an explanation.
Unexpected fields, including client-supplied IDs, are rejected. Unknown job
IDs return 404. Execution failures appear as a `failed` job with an error
and worker logs.

When your PDL needs a roster sidecar, send it explicitly. The API never
implicitly attaches the shipped roster to an uploaded document. For the
shipped scenario, submit both `s1-soja.pdl.yaml` and `s1-soja.roster.yaml`.

### Complete submission and polling example

Run this Python script from the repository root while the API is running;
it uses only the standard library:

```python
import json
import time
import urllib.request
from pathlib import Path

base = "http://localhost:8000"
scenarios = Path("src/provider_simenv/scenarios")
payload = {
    "pdl": (scenarios / "s1-soja.pdl.yaml").read_text(encoding="utf-8"),
    "roster": (scenarios / "s1-soja.roster.yaml").read_text(encoding="utf-8"),
    "cascade": "soy_crisis_cascade",
    "label": "API example",
}
request = urllib.request.Request(
    base + "/simulations",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(request) as response:
    job = json.load(response)
run_id = job["id"]
print("Run:", run_id)

while True:
    with urllib.request.urlopen(f"{base}/simulations/{run_id}") as response:
        job = json.load(response)
    print(job["status"], job["progress"])
    if job["status"] in ("completed", "failed"):
        break
    time.sleep(1)

offset = 0
while True:
    url = f"{base}/simulations/{run_id}/logs?offset={offset}&limit=16384"
    with urllib.request.urlopen(url) as response:
        chunk = json.load(response)
    print(chunk["text"], end="")
    if chunk["next_offset"] == offset:
        break
    offset = chunk["next_offset"]
if job["error"]:
    print("Error:", job["error"])
```

List running jobs independently:

```bash
curl http://localhost:8000/simulations/running
curl 'http://localhost:8000/simulations?limit=10&offset=0'
```

### Job status and progress

The job representation includes `id`, `status`, `label`, `cascade`,
`created_at`, `started_at`, `finished_at`, `error`, and `progress`.
Timestamps are UTC; unset timestamps and errors are null.

States are `queued` → `running` → `completed` or `failed`.
Queued jobs start at zero progress. While running, progress reports:

```json
{
  "scenario_id": 1,
  "step": 100,
  "scenario_total_steps": 365,
  "completed_steps": 100,
  "total_steps": 365,
  "percent_complete": 27.397260273972602
}
```

`step` counts completed steps in the current scenario, not a zero-based
step index. `scenario_id` is null before execution and 1 for the submitted
PDL scenario. Each API submission executes exactly one simulation with the
submitted disruptions; no baseline simulation is added implicitly.
`completed_steps` equals `step`, and `total_steps` equals
`scenario_total_steps`. The bundled template supplies
engine parameters and duration (365 periods by default);
submitted PDL supplies topology, events, and cascade timing.

A job becomes completed only after output saving succeeds and its worker
exits successfully. It can still be running at 100 percent while saving.
Failures retain the last known progress and an error explanation.

### Logs

`GET /simulations/{id}/logs?offset=0&limit=16384` returns:

```json
{"text": "worker output...", "offset": 0, "next_offset": 16}
```

Offsets are bytes; use `next_offset` for the next request. `limit` defaults
to 16384 bytes and is capped at 65536. Before any log output or at the end
of a log, `text` is empty and `next_offset` equals `offset`. Chunks decode
as UTF-8 with replacement for split multibyte characters. Both stdout and
stderr are captured.

### Preserved inputs for frontend reference creation

`GET /simulations/{id}/inputs` is read-only. It returns parsed JSON-compatible
`pdl`, `roster` (null when absent), the resolved nonempty `cascade`, preserved
row-0 `parameters`, `current_parameters` for a new ordinary submission, and
`evidence` (`preserved` before execution hashes exist, or `execution-hashes`).
Only the scenario ID is excluded from parameter maps; duration, seed, run count
and all other engine settings remain included.

The endpoint checks job membership before reading paths. Unknown jobs return
404. Deleted, modified, malformed or unsupported preserved inputs return 409.
Completed jobs require their execution manifest and scenario-1 CSV; PDL/roster
bytes are checked against recorded hashes, including recorded roster absence,
and executed parameters must agree with the copied template. Missing evidence
never downgrades a completed job to `preserved`. Reads are bounded to 8 MiB per
file and 1,000 CSV rows. Parameters outside the exact JSON integer range are
rejected rather than rounded into a false match. YAML-only values are not coerced.

The frontend removes all events and uses an empty cascade timeline while
preserving non-event PDL declarations and roster economics. JSON text is valid
YAML for the existing POST endpoint. It compares canonical recipes and parameters,
then validates the accepted job inputs again before and after execution. This
does not attest historical template hashes or equal runtime/agent revisions.
Historical CLI runs are not API jobs; deleted API inputs cannot be reconstructed
from a PDL filename. Existing recorded scenario-0 playback remains available.

## Data layout and CSV results

```text
<data-root>/
  jobs.sqlite3
  jobs/<id>/
    context.json
    input/scenario.pdl.yaml
    input/scenario.roster.yaml       # when submitted
    input/SimulatorScenarios_template.csv
    input/SimulatorScenarios.csv
    output/runs.json
    output/<id>/Result_Simulator_*.csv
    progress.json
    simulation.log
```

Each job has independent inputs and outputs, and never changes the bundled
working CSV. The output registry uses the same ID returned by the API, and
each job is also recorded in PostgreSQL under that ID.

To export a job to JSON for offline analysis, pass its ID and its own PDL copy. A job runs
the PDL and roster it was submitted with, and the exporter refuses either file
if its hash does not match the run's. The job's roster copy sits beside its PDL
copy, so pointing `--pdl` at the job's input folder picks up both:

```bash
python -m provider_simenv.export_bundle --run <id> \
  --pdl <data-root>/jobs/<id>/input/scenario.pdl.yaml --scenario 1 \
  --output exports/<id>.json
```

To read the job's CSV files instead of PostgreSQL:

```bash
python -m provider_simenv.export_bundle --source csv \
  --input <data-root>/jobs/<id>/output/<id> \
  --pdl <data-root>/jobs/<id>/input/scenario.pdl.yaml --scenario 1 \
  --output exports/<id>.json
```

For Compose, first copy the job directory from the container and use
`./api-job` in place of `<data-root>/jobs/<id>`:

```bash
docker compose -f compose.api.yml cp api:/data/jobs/<id> ./api-job
```

The API image includes PostgreSQL client support; the database itself is set
up as described in the repository README.
