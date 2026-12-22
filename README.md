# Genshin Team Lab

A local fourth-slot team companion. **Roadmap refinement:** import your GOOD inventory, choose three owned characters, and compare account-aware fourth-slot estimates across four goals. Twenty partial researched profiles support numeric calculations; unsupported candidates remain unranked.

[Test results and verification steps](TESTING.md)

Start with the synthetic roster before importing personal data. Review the
[security and risk register](SECURITY.md) for retention, deletion and optional
cloud processing. [Data sources](DATA_SOURCES.md) records upstream licences
and coverage limits.

**Unofficial fan project.** Genshin Team Lab is independent of miHoYo and
HoYoverse. Neither company sponsors or endorses it. Genshin Impact, its
trademarks and game content belong to their respective rights holders.
Third-party software retains its own licence terms.

## Launch on Windows
Double-click `launch.cmd` in this folder. It uses the project virtual environment, starts the loopback server and opens your default browser at http://127.0.0.1:8000. You can also open that URL in Firefox. Keep the launcher window open; press Ctrl+C to stop the server. Use `stop.cmd` to stop the background instance started during development; it checks that the local port belongs to Team Lab before stopping it.

On a fresh copy the launcher runs setup automatically. Use Python 3.12 for the tested environment. Small pinned packages are downloaded on first setup; no Docker, Node build, cloud service or paid API is required. If Python is absent, install Python from https://www.python.org/downloads/windows/ or set `GENSHIN_PYTHON` to an existing Python executable. No system security settings are changed.

If another Genshin Team Lab instance is already on port 8000, the launcher opens it. If an unrelated program owns that port, it reports the conflict instead of stopping it.

## Try it
1. Open Team Builder. Start with the sample core, or click **Import GOOD file** and choose your scanner's JSON export.
2. Click one of the first three slots, search or filter by element, and select a different character. Selected teammates are unavailable in the picker.
3. Choose exactly one goal. Candidate order and calculated/heuristic scores update while the core stays selected.
4. Expand a candidate to inspect reasoning, buff recipients, core damage changes, defensive capacity, application opportunities, sources and missing mechanics. Reference combat setup selects a core driver, one Swirl element, fixed HP, confirmed Neuvillette/Marechaussee stacks, counter charges and conditional equipment triggers. Gauge/reaction details explain isolated aura consumption and per-event values without assigning ownership.
5. Click **Compare** on up to three candidate cards to inspect trade-offs. Expand **Combat scenarios** to apply a preset or save/load a named setup locally. Comparison JSON and optional gcsim drafts download only when you click their controls. Draft exports use the first shortlisted candidate and block unsupported builds.
6. Use **Ask about** on a candidate for grounded follow-up explanations. Deterministic replies need no model or network. Optional local/cloud providers require setup; cloud also requires a fresh send checkbox per reply. Review the evidence before using them. Candidate search, computed-score filtering and 24-item pages keep large rosters manageable.
7. Browse Inventory to inspect exported character builds, weapons and artifacts. Data & Mechanics searches the pinned roster and displays source descriptions and coverage gaps.

Character monograms are placeholders for future licensed artwork. Data is bundled; the app has no normal-use third-party requests. Refresh resets team selection but preserves the active imported account in local SQLite storage.

## GOOD import and privacy
GOOD versions 1, 2 and 3 are supported against the inspected core schema. Files are limited to 10 MiB. Import replaces the active account, while retaining five local snapshots; omitted categories are empty, not merged silently. No HoYoverse credentials are required and no account data is sent outside your PC.

Levels, ascension, constellations, exported talents, equipped locations and artifact substat values are preserved. Unknown identifiers and extra fields remain in local storage; invalid records are quarantined and reported. Conflicting equipped weapons/artifact slots are displayed without picking one. Traveler variants share an equipment location and one team persona. Reviewed C3/C5 talent bonuses are applied to exported base values ≤10. Values above 10 are preserved and treated as already effective with an ambiguity warning. Unlisted constellation effects remain excluded.

Failed structural imports leave the existing account unchanged. **Use demo** switches to the bundled sample without deleting stored imports. Reimport an export to reactivate it. The database is `data/accounts/accounts.sqlite3` and is ignored by Git; keep it private when copying the project.

The fixture `tests/fixtures/synthetic-good-v3.json` contains a synthetic 12-character, 12-weapon, 60-artifact account for trying import. The reference export in `references/` was not opened by development tools. An account imported by the user remains active and was preserved during Phase 3 browser verification.

Baseline stats use level/ascension curves, equipped weapon stats, artifact main/substats and supported bonuses. Limited effects and action packages now react to investment. Direct damage is a partial reference estimate, not total simulated team DPS. Defense/reaction/overall scores are documented heuristics. Energy sustainability, aura consumption/ownership, unlisted passives/constellations, most equipment effects and newer combat systems remain unmodeled. These omissions can change rankings; this is not an exhaustive optimal-team solver.

## Development
Runtime: Python/FastAPI plus static HTML/CSS/ES modules. This simpler frontend is deliberate: one server, no frontend build toolchain, and native radio/dialog controls. The API is independent of presentation and can support React later if needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe tools/check_game_data.py
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

OpenAPI schema: http://127.0.0.1:8000/openapi.json. CDN-based API documentation is disabled to keep this app offline during normal use. Paths are resolved from this project, not a fixed username. `references/` and local account storage are excluded from Git.

Read AGENTS.md, ROADMAP.md, PROGRESS.md, DATA_SOURCES.md and RECOMMENDATION_LOGIC.md for scope, verification, sources and limitations. Phase 5 adds candidate comparisons, browser-local scenarios and guarded optional gcsim draft export. Phase 4 limits remain: 20 partial profiles, no complete team aura/energy/health timeline, no exhaustive optimizer, and transformative/additive reaction constants now extend to 100; Crystallize above 90 remains unknown.


## Optional local gcsim
No simulator is bundled or automatically installed. Prepare a draft from the shortlist, review its assumptions, and use a separately installed official gcsim CLI. Export mappings are deliberately limited; unsupported/ambiguous builds produce specific errors instead of substitutes. Official gcsim v2.48.8 was hash-verified and run on synthetic builds. Three supported fourth-slot exports passed 1,000 iterations each with no failed actions; one isolated Zhongli event passed an independent 10,000-iteration reference check. This validates limited exports and one numeric event, not full roster or sustained rotations. A development CLI is available in ignored .tmp/gcsim-v2.48.8/gcsim.exe; it is not distributed with project source. Keep account-derived configs/results private.

The optional process adapter never serves results or opens a browser:
```powershell
.\.venv\Scripts\python.exe tools/run_gcsim.py --exe C:\path\to\gcsim.exe --config C:\path\to\team-lab-gcsim-draft.txt --name my-result.json
```
Results and engine-version metadata stay in ignored `data/accounts/simulations/`. Existing result filenames are protected; execution times out after 60 seconds. External simulation results are not mixed into heuristic rankings. gcsim is separately licensed AGPLv3+; see DATA_SOURCES.md.

All six milestones are implemented with explicit partial-mechanics and optional-integration limits. Ongoing work can expand roster coverage and validate configured models/simulators. Deterministic remains the default. Optional model adapters are implemented but live service/API compatibility has not been verified here.


## Optional explanations and data checks
Open Settings → **Optional provider setup** for local Ollama or user-configured OpenAI environment variables. See [local setup page](http://127.0.0.1:8000/static/ai-setup.html). No key is entered in the browser or saved to Git. Cloud is disabled unless explicitly enabled and every reply needs consent to send the reviewed summary/question. Questions and replies remain in temporary browser memory; previous chat history is not sent. Models select IDs from server-prepared statements. Only those original statements are displayed; model-written mechanics and numeric claims are rejected. Invalid IDs or provider failures fall back to deterministic replies. Selection relevance and underlying partial mechanics remain limitations; no live provider was called.

Verify bundled data offline with `.venv/Scripts/python.exe tools/check_game_data.py`. Inspect pinned public updates without writing files with `.venv/Scripts/python.exe tools/update_game_data.py --dry-run`. New commits require `--activate-reviewed` after reviewing coverage, identifiers and mechanical parameters. Restart Team Lab and run the regression suite after updates; hash checks do not establish current-game completeness. Use `tools/benchmark_team_lab.py` for a synthetic-only benchmark.

## Refinement controls and simulation results
Jean and Furina now have partial researched support profiles. Confirmed Furina Fanfare and Jean particle pickup are explicit controls; no automatic max-stack inference. Furina personal damage is cast-only and sustained Salon application remains unknown.

Inspect an external simulation result in Team Builder to load a local schema-4.2 gcsim JSON file. It shows mean/standard deviation, character contribution, failed actions and the exact script, without account replacement, execution or rank changes. Files from different builds/rotations must not be treated as controlled comparisons.

Heuristic weights are editable in data/mechanics/scoring.json. Restart the app after editing; bounds and unknown fields are validated, and the active rules/version appear under Combat assumptions. Damage, defensive and reaction modes remain distinct. See docs/requirements-audit.md for unresolved requirements.

## Broader coverage (Sections 4, 5, 6 and 8 work)
Data & Mechanics now exposes structured source coefficient fields for all 129 catalog entries, separate from the 20 executable researched profiles. External engine setup acceptance was verified for 118 character identities, 244 weapons and 55 artifact sets at level 100. This is not full combat validation. Use **Export builds only** for supported identities/equipment outside the reviewed action templates; add an appropriate researched rotation externally. Ambiguous talents and unidentified Traveler gender block export explicitly.

The result viewer now reports reaction trigger attribution, target aura uptime, energy received and field time from an actual imported simulation. It does not infer reactions from hit counts or establish exclusive Lunar damage ownership. Additional isolated references include current Shatter, Electro-Charged tick and Crystallize constants.

Reproduce the engine registry and numeric extensions with `python tools/build_engine_registry.py --exe <installed-gcsim-path>` using the exact pinned engine commit. The public updater preserves independent engine provenance and checks shared reaction-table agreement; dry runs do not activate data. See DATA_SOURCES.md and the requirements audit for unresolved advanced/reference/release coverage.

### Roster-wide formula calculator
Open Data & Mechanics, select a character's source descriptions, then calculate the equipped build (or an explicitly synthetic reference if unowned). Fourth-slot cards also offer Calculate party formulas. The local browser evaluates conditional hit damage, healing, shields, stats and kit parameters across 127 combat identities in the catalog. Confirm condition states explicitly. Per-hit alternatives are not rotations and must not be added together as total DPS. Default ranking still uses the limited action profiles; full temporal combat coverage remains unfinished.
Developer rebuild: run tools/vendor_formula_library.py, install pinned esbuild 0.28.2 and fflate 0.8.2 into .tmp/formula-build, then node tools/build_formula_library.mjs. Retain the shipped MIT license and reviewed patch/provenance files. Users need neither Node nor an online service to run the shipped module.

The formula dialog includes a **Lunar & Stellar per-event reference calculator**, based on the linked KQM guides. Supply confirmed contributors and special modifiers; blank values remain unknown. Its optional Polestar helper derives the recorded count from confirmed application times. These calculations stay local and do not replace the reference ranking or mutate your account.

Stellar Vortex confirmed-event reference: one local area starts empty; a multi-target creation attack creates only level 1. Two later reactions grow it to level 2 without extending the three-second timer; five later reactions detonate it early without increasing the level-2 damage coefficient. Explosions apply 1U Cryo and open a five-second high-jump opportunity; consumption is not inferred. Simultaneous reset/detonation/creation ordering remains unknown when the sources do not settle it. The UI derives an explicit current/last-explosion level for the isolated formula; it does not infer enablers or contributors.

Team Builder now screens composition and field competition before comparing partial scores. Nefer/Skirk remain default drivers. **Reference combat setup → Team passives and equipped support triggers** exposes confirmed Skirk/Citlali/Vodyanitsa and actual-item conditions. Skirk’s burst-only option permits another driver but retains unknown burst damage. Full Sections 5/6 acceptance is tracked in docs/sections-5-6-acceptance.md.

## Licence

The [MIT License](LICENSE) covers this project’s original source code.
Third-party libraries, datasets, game content and trademarks remain subject
to their respective licences and rights. See [third-party notices](THIRD_PARTY.md)
and [data sources](DATA_SOURCES.md).
