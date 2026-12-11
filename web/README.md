# provider-simenv — web frontend

3D globe for the PROVIDER soy supply chain: configure a disruption, run it on the
simulation API, and play back the recorded result against a disruption-free reference.

> Recorded playback is the only data path. Without `VITE_PLAYBACK_API_BASE_URL` the app
> shows a configuration message instead of the globe.

---

## Quick start

| Goal | Command (from the repository root unless noted) | Open |
|---|---|---|
| Full stack: frontend, both APIs, PostgreSQL | `docker compose -f compose.playback.yml up --build -d` | http://localhost:8080 |
| Frontend development (APIs running elsewhere) | `cd web && npm ci && npm run dev` with `VITE_PLAYBACK_API_BASE_URL` set | http://localhost:5173 |
| Production build | `cd web && VITE_PLAYBACK_API_BASE_URL=http://localhost:8001 npm run build` (runs `tsc -b` first) → `web/dist/` | `npm run preview` → http://localhost:4173 |

Details on the playback API, buffering and data fidelity: [Database playback](../docs/playback.md).

### Production build and preview

`VITE_PLAYBACK_API_BASE_URL` is compiled into the build. Set it when you run
`npm run build`; setting it for `npm run preview` changes nothing, because preview only
serves the finished `web/dist/`. A build made without it shows only the configuration
message.

```bash
cd web
VITE_PLAYBACK_API_BASE_URL=http://localhost:8001 npm run build
npm run preview
```

In PowerShell, set the variable first:

```powershell
cd web
$env:VITE_PLAYBACK_API_BASE_URL = "http://localhost:8001"
npm run build
npm run preview
```

The preview runs at `http://localhost:4173`, and the playback API must allow that
origin: start it with `SIMENV_PLAYBACK_ALLOWED_ORIGINS=http://localhost:4173` (several
origins are comma-separated, e.g. `http://localhost:5173,http://localhost:4173`). The
Compose stack only allows `http://localhost:8080`. Open the preview under the same host
name you allowed: `localhost` and `127.0.0.1` are different origins.

---

## How the pieces fit

```mermaid
flowchart LR
    UI["Frontend<br/>(this directory)"]
    SIM["Simulation API<br/>:8000"]
    PB["Playback API<br/>:8001"]
    DB[("PostgreSQL<br/>sim_* views")]
    UI -- "Run simulation<br/>PDL + roster" --> SIM
    SIM -- "records each run" --> DB
    DB --> PB
    PB -- "runs, scenes, frames" --> UI
```

| Component | Required | Role |
|---|---|---|
| Node.js 20+ / npm 10+ | yes | Builds and serves the frontend |
| WebGL browser | yes | The globe is rendered with three.js |
| Playback API | yes | Serves recorded runs (`VITE_PLAYBACK_API_BASE_URL`) |
| PostgreSQL | yes | Simulation writes runs, playback API reads them. The frontend never connects directly |
| Simulation API | for **Run simulation** | Accepts generated PDL/roster, reports job progress. See [`docs/api.md`](../docs/api.md) |

Inside the frontend, `src/main.tsx` is the only place the data source is chosen.
`src/data/httpPlaybackSource.ts` reads the playback API and validates every payload
(scenes pass through `parseBundle` in `src/data/staticJsonSource.ts`). Coordinates are
not in the recorded data: they come from `src/data/gazetteer.ts`, keyed by PDL entity id,
and are approximate.

To export a run to JSON for offline analysis, see `provider_simenv.export_bundle` in the
root `README.md`. The frontend does not read those files.

---

## Configuration

| Variable | Default | Used by | Purpose |
|---|---|---|---|
| `VITE_PLAYBACK_API_BASE_URL` | – (required) | build / dev | Playback API address, e.g. `http://localhost:8001`. Read when Vite builds or serves dev, not by `npm run preview` |
| `VITE_SIMENV_API_BASE_URL` | `/api` | build / dev | Browser-visible simulation API prefix |
| `SIMENV_API_TARGET` | `http://127.0.0.1:8000` | Vite dev/preview proxy | Upstream for `/api`. Set in the shell or `web/.env.local`, restart Vite |

- **Development:** Vite proxies `/api/*` to `SIMENV_API_TARGET`, so no CORS is needed.
- **Production:** serve `web/dist/` and reverse-proxy `/api/` to the API, stripping the
  prefix (`/api/simulations` → `/simulations`). The Vite proxy is not part of the build.
  A cross-origin API URL needs CORS on the API; the default service does not enable it.

---

## Scripts

| Command | Purpose |
|---|---|
| `npm run dev` | Dev server with hot reload (port 5173) |
| `npm run build` / `npm run preview` | Production build into `web/dist/` / serve it locally |
| `npm run typecheck` / `npm run lint` | Quality gates used in review |
| `npm run test:playback` | Unit tests: buffering, projection, status, references, parser |
| `npm run test:playback-browser` | Browser fixtures: playback, globe, selection, references |
| `npm run test:tutorial` | Browser fixtures: tutorial lifecycle and reachability |
| `npm run test:responsive-playback` | Browser fixtures: layout breakpoints and indicator defaults |
| `npm run test:simulation` | Acceptance against the **real** API (see [Testing](#testing)) |

---

## Using the app

### Layout

| Condition | Layout |
|---|---|
| Application width ≥ 1160 px and height > 540 px | Three columns: left sidebar 300 px · globe (min 360 px) · configurator. Sidebars start 24 px from the top and scroll on their own |
| Configurator width | 320 px at 1160–1500 px, 420 px above 1500 px |
| Width < 1160 px or height ≤ 540 px | Scrollable page flow; header and **Restart tutorial** come first |
| Indicator cards | Collapsed by default at width ≤ 1500 px **or** height ≤ 800 px, expanded otherwise |

- Left sidebar: **Recorded playback** above **Disturbance impact**, each with its own
  **Hide/Show** that keeps selection and playback.
- **Show/Hide indicators** keeps play/pause, seeking and the step/soy/shock readout.
  An explicit choice survives resizes and run changes for the page session; reload resets it.
- The globe stays still until you drag it; scroll to zoom.

Responsive captures: [playback.md](../docs/playback.md#responsive-playback-layout).

### Playback controls

| Control | Behaviour |
|---|---|
| **− / +** speed | 0.25× · 0.5× · **1×** · 2× · 4× = 240 · 120 · **60** · 30 · 15 ms per step. Keeps play/pause; survives run changes; reload resets to 1× |
| **Previous / Next step** | Always pauses. Clicks accumulate on the latest requested step and clamp at the first/last recorded step (no wrap) |
| Slider | Seeking pauses |
| Autoplay | Wraps from last to first step |

Current and reference values are shown as one matched pair: while a page loads, step,
colors and values hold together instead of flashing gray.

### Scenario configurator and execution

The **PDL configurator** (right panel) tunes the soy crisis cascade with sliders and
switches, then copies/downloads the generated `*.pdl.yaml` plus matching
`*.roster.yaml`, or runs them directly.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> queued: Run simulation
    queued --> running
    running --> completed
    running --> failed
    completed --> Playback: View results (exact run, scenario 1)
```

| Topic | Rule |
|---|---|
| Cascade | Fixed to **Soy crisis cascade** in the UI; the API/CLI support other cascades |
| Request | Current PDL preview, roster preview, cascade and scenario name (as run label) |
| Monitoring | Polls once per second; button locked while the job is active; survives panel hide/show |
| Edits after submission | Apply to the next run and are labeled **Unsubmitted edits for the next run** |
| Errors / timeouts | Shown in the panel; **Retry monitoring** re-polls the same run ID. Requests time out after 15 s — check `GET /simulations` before resubmitting |
| Leaving the page | Stops browser monitoring, not the job (`GET /simulations/{id}`, `…/logs`) |
| Economics in the roster | Cost shares, throughput and bindings are not edited by the configurator. See [Economic models](../docs/economic-models.md) |
| CLI run of a saved scenario | `python -m provider_simenv.main --pdl /path/to/generated-scenario.pdl.yaml` (keep both files side by side) |

Local API without Docker (Python 3.10+, repository root):

```bash
pip install -e '.[api,db]'
SIMENV_API_DATA_DIR=./data/api \
PROVIDER_SIMENV_POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/provider_simenv \
  uvicorn provider_simenv.api.app:app --host 127.0.0.1 --port 8000 --workers 1
```

### Disturbance impact

**Status colors** — every applicable metric contributes; prices worsen upward, quantities downward.

| Color | Meaning | Relative adverse change | Capacity utilization |
|---|---|---|---|
| Green | near reference / low pressure | ≤ 5 % | < 80 % |
| Amber | elevated | 20 % | ≥ 80 % |
| Red | severe | ≥ 50 % | ≥ 95 % |
| Gray | unavailable | missing / zero reference, no quote | – |

Values between thresholds are interpolated. Policy: `src/playback/status.ts`; palette:
`src/design/tokens.ts`. Inactivity is red. Known adverse evidence survives incomplete
coverage; green-only evidence with gaps stays gray.

**Reference condition**

| Option | How it works | Limits |
|---|---|---|
| Disruption-free reference (automatic, default) | Finds a compatible scenario 0 or a verified empty-events run, attaches to a matching queued one, or submits one no-disruption job and waits until it is playable | Eligibility uses preserved PDL/roster and parameters, structure, coverage and initial agent identities. External scenario 0 is structurally compatible only |
| Relative to scenario start | Compares with the first recorded step | Cannot reveal disturbances already present at step 0 |

**Inspecting components**

- Select by clicking a marker or its label (Enter/Space), or via **Inspect component**;
  both stay in sync. Selecting never pauses playback or moves the sidebar.
- Details show the strongest metric and agent, current and reference values, percentage
  change and missing-data explanations. Pooled livestock markers select their shared component.
- Names are shown in English everywhere, including older recordings with German metadata;
  recorded values and identities are unchanged.
- Arcs take the color of their **source** component; an ocean arc leaving a port uses that
  port's own evidence (e.g. **Santos → Rotterdam**, **Paranaguá → Hamburg**). Sea-transport
  agents are recorded but not shown as nodes.
- Transport metrics: effective capacity, output available, asking price, utilization,
  participation. Capacity loss can coexist with unchanged output; it does not prove
  downstream harm ([Santos investigation](../docs/economic-models.md#santos-capacity-investigation-issue-84)).
- Old runs without these recordings stay gray; rerun the simulation to obtain them.
- The timeline shows network-wide soy/feed prices, soy supply and average transport utilization.

Rules, limitations and screenshots: [playback.md](../docs/playback.md#workshop-status-and-references).

### Interactive tutorial

Opens on the first visit and walks through eleven steps:

| # | Step | # | Step |
|---|---|---|---|
| 1 | Scenario name | 7 | Speed |
| 2 | Disruption settings | 8 | Manual stepping |
| 3 | Execution (**Run simulation**) | 9 | Reference and legend |
| 4 | Results (**View results**) | 10 | Component evidence |
| 5 | Recorded run selection | 11 | Network indicators |
| 6 | Timeline | | |

| Action | Effect |
|---|---|
| **Back / Next** | Always available, even before a target exists. The tour opens panels and reveals targets but never edits inputs, submits, picks runs or seeks |
| Step 3 / step 4 | Advance only after your own **Run simulation** is accepted / your **View results** opened that exact run. Errors stay on the step |
| **Close for session** / Escape | Hidden until reload; an unfinished tour restarts at step 1 |
| **Finish** | Remembered in this browser; **Restart tutorial** clears it and keeps the language |
| **English / Deutsch** | Switches tutorial text only; stored locally (session-only if `localStorage` is blocked) |
| Keyboard | Non-modal region: Tab reaches popup and app; focus returns to the opener on dismissal |

Screenshots and provenance: [playback.md](../docs/playback.md#tutorial-review-evidence).

---

## Testing

| Suite | Needs | Covers |
|---|---|---|
| `test:playback` | Node only | Buffer, projection, status rules, references, scene parser, no static path |
| `test:playback-browser`, `test:tutorial`, `test:responsive-playback` | Chromium + Vite dev server with a playback URL; API responses are intercepted | UI behaviour without a real database/API |
| `test:simulation` | Real simulation API (idle), PostgreSQL, Vite dev server | Two edited soy jobs end to end: exact PDL/roster, lock, monitoring, 365-step completion, **View results**, shared automatic reference |

```bash
npx playwright install --with-deps chromium            # once

# Terminal 1 — fixture server (the tests intercept this origin)
VITE_PLAYBACK_API_BASE_URL=http://127.0.0.1:8079 npm run dev -- --host 127.0.0.1 --port 5179 --strictPort

# Terminal 2
export SIMENV_WEB_URL=http://127.0.0.1:5179 SIMENV_TEST_PLAYBACK_ORIGIN=http://127.0.0.1:8079
npm run test:tutorial
npm run test:responsive-playback
npm run test:playback-browser
```

| Test variable | Default | Purpose |
|---|---|---|
| `SIMENV_WEB_URL` | `http://127.0.0.1:5173` | Frontend under test |
| `SIMENV_TEST_PLAYBACK_ORIGIN` | `http://127.0.0.1:8001` | Must match the frontend's playback URL |
| `SIMENV_TEST_TIMEOUT_MS` | `120000` | Per-run wait in `test:simulation` |

`test:simulation` may submit one extra reference job if none is recorded and assumes the
API's 365-step template.

---

## Project layout

```
web/
├── index.html
├── vite.config.ts            three/globe.gl split into vendor chunks
├── public/textures/          blue-marble, topology, night-sky
└── src/
    ├── main.tsx              composition root — picks the playback source
    ├── App.tsx               loads runs and scenes, owns playback state
    ├── data/                 types, playback source, scene parser, gazetteer
    ├── design/tokens.ts      colours, globe/atmosphere and arc settings
    ├── globe/                GlobeView + arc geometry helpers
    ├── configurator/         controls, PDL/roster generation, API execution
    ├── playback/             timeline, status, references, buffering
    └── tutorial/             interactive tour
```

`node_modules/` and `dist/` are gitignored; `package-lock.json` is committed (use `npm ci`).

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| "Playback API not configured" | Built or started without `VITE_PLAYBACK_API_BASE_URL`; set it and restart/rebuild |
| Blank globe, no errors | No WebGL. Check `chrome://gpu`; use a normal browser window, not an IDE preview |
| Markers missing | Entity id not in `src/data/gazetteer.ts`; the console logs `[gazetteer] not rendered — …` |
| Large chunk warning on build | Expected: three.js and globe.gl are split into vendor chunks (`vite.config.ts`) |
| Run accepted but no response | Check `GET /simulations` before resubmitting; the job may be running |
