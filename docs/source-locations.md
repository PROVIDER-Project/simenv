# Published source locations for environment migration

The December 9, 2026 local-change inventory identified these items:

| Item | Published location |
| --- | --- |
| PR issue-closing instructions formerly staged only in the main checkout | [simenv `docs/publish-local-state`](https://github.com/PROVIDER-Project/simenv/tree/docs/publish-local-state), `AGENTS.md` |
| Historical reference checkout's `build_roster()` sidecar-name correction | Already in [simenv `main`](https://github.com/PROVIDER-Project/simenv/tree/main), introduced by commit `089e604` (database playback, PR #58); `src/provider_simenv/topology.py` calls `sidecar_path(pdl_path)` and uses local `roster_path` |
| Economic/market agent dependency | [provider-agents `main`](https://github.com/PROVIDER-Project/provider-agents/tree/main), inspected at `27f6036`; `pyproject.toml` deliberately follows `main` |

For the local topology edit, the detached reference checkout was at `2419439`.
The same functional correction is already upstream; there is no separate missing
code change to reapply. Untracked `web/node_modules` entries in review worktrees
are dependency-installation artifacts; regenerate dependencies from the lockfile.

When moving hosts, install the current declared `provider-agents` dependency.
An older installed wheel can lack `provider_agents.offis_agents.economics` even
when this repository is current. The source reference above identifies the
dependency used for publication verification; it does not change the moving-main
dependency policy. Private runtime settings, databases and generated runs need a
separate private migration backup.
