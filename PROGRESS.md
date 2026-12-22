## 2026-10-12 — Broad Sections 4/5/6/8 coverage pass

The user asked why the previous addition stopped at Jean/Furina and requested completion of Sections 4,5,6,8. Clarified that the two-character batch was an implementation choice, not user scope. This pass replaces narrow identity lists with broad source-backed coverage; it does not falsely declare advanced sections complete.

- capabilities.py now exposes structured source coefficient fields, ability types, constellation identities and exact source-identified talent upgrades for every catalog identity. Unknown scope/ICD/gauge/trigger remains null. Twenty researched executable profiles remain separate.
- Pinned gcsim name tables generated 118 character, 244 weapon, 55 artifact mappings. All accepted synthetic level-100/C6 setup checks. Initial validation fixture omissions (target/weapon) were fixed before acceptance was recorded; no rejected setup was called supported.
- Build-only API/UI exports broad mapped builds without inventing rotations. Reviewed action templates remain gated. Actual equipment/talents preserved; ambiguous >10 talents, unmapped equipment and unidentified Traveler gender block export.
- Independent level-100 Zhongli single-event check: reference 17,133.7 vs engine mean 17,183.91, within statistical tolerance; no support casts/reactions. This validates that event/build, not every kit.
- External result reader now validates and exposes per-actor reaction triggers, aura uptime percentages, energy received and field time. Multi-owner Lunar damage is not inferred from trigger counts. Source-stat keys/quantities bounded.
- Additional isolated numeric functions: Shatter coefficient 3, single EC tick coefficient 2, Crystallize shield absorption (not damage). Crystallize table extracted from pinned GO. Transformative/additive level constants through 100 extracted from pinned engine; shared 1–90 values exactly match GO. No extrapolation or copied engine code.
- Registry, license, extended and Crystallize files hashed in manifest. Reproducible generator/updater guards, preserved independent provenance, and ten-bundle integrity check. Actual public updater dry run passed 129/252/63 with existing explicit source gaps and no activation.
- Automated suite: **158 passed**, existing upstream deprecation warning only. Asset syntax/integrity checks passed. API/app 0.8.0. No account import, replacement, demo switch, direct reference-export read or live model call. Browser Data & Mechanics shows 129 source records, 20 reference profiles and 118/244/55 setup acceptance. Ganyu (without a reference profile) showed structured coefficient fields and successfully prepared an actual-account build-only export with no invented actions. No config download/execution was performed on the account. Synthetic result inspection showed per-actor Vaporize/Swirl triggers, target Hydro/Pyro uptime, energy sources and field time. Account remained at 112 owned characters. No console errors. Screenshot: docs/broad-coverage-preview.png.

Open work: those four sections are still partial until full executable mechanics/equipment, automatic mixed-aura/health/energy/new reaction models, unmapped entities and released-roster verification are complete. See requirements audit. Broad identity coverage is not full default ranking coverage.

## 2026-10-12 — Audit completion work, first verified refinement pass

The user authorized sustained work through all partial requirements. This pass advances Sections 1/3/4/6/9/10/12/14/17; the full project remains in progress.

- Runtime supports.json reproducibly adds Jean and Furina (20 partial profiles). Jean: ATK-based cast/active field healing, C4 Anemo resistance, C6 field mitigation, explicit C2 pickup/speed without invented hit counts. Furina: C1 starter/cap and actual talent/C3 conversion, maintained confirmed Fanfare, party damage/incoming healing, burst-hit starter rules, cast-only personal/application packages with unknown Salon streams. Omitted C6/HP timelines and other passives remain explicit.
- Incoming/outgoing healing bonuses add. Defensive scoring now credits supported improvements to existing healers; fixed Kuki low-HP bonus interaction. Source KQM healing formula.
- Optional providers return only 1–8 distinct statement IDs. The server rejects new prose, extra fields and invalid IDs, renders only its own prepared statements and mandatory coverage limits. Digit-only guard removed. No live model request or paid enablement. Contract tests mock providers.
- Scoring coefficients moved to validated versioned JSON, exposed under assumptions. Modes remain distinct; editable project rules require restart. Unknown overall terms still receive no credit and can bias order.
- Official gcsim v2.48.8 Windows CLI (35.4 MiB) and AGPL license downloaded to ignored workspace .tmp, verified against official release SHA-256. No installer, autoupdater or server flags. Separate process only; no engine code copied.
- Actual external adapter ran synthetic four-character exports. Corrected setup order so defense/ATK casts precede snapshot damage. Initial Fischl test exposed swap_cd failures; one-second swap allowance fixed them. Final Bennett/Zhongli/Fischl comparisons each completed 1,000 iterations with no warnings or failed actions. Cast durations differ; the 20s limit can truncate attempted driver attacks. These are simple templates, not optimal/sustained rotations.
- Independent synthetic Zhongli single burst: 10,000 engine iterations, reference 15,697.9 vs simulator mean 15,739.94, within five-standard-error tolerance. docs/gcsim-reference-check.json and docs/gcsim-comparison-check.json contain synthetic-only evidence.
- New bounded local external-result API/viewer for schema 4.2: mean/spread, character DPS, failed actions and exact script. No execution, persistence, current-account matching or rank mutation. Uploaded-file authenticity is explicitly unknown.
- Found and corrected a previous assumption: Astral Mark is inventory metadata, not a stat modification. Marked builds/exports no longer become unsupported solely because of the flag. Empty-key zero substats are harmless GOOD placeholders; nonzero unidentified stats still block complete calculations. Original records remain unchanged.
- Final automated suite: **152 passed**, one existing upstream Starlette/HTTPX deprecation warning. Frontend syntax and seven offline bundle integrity checks passed. Active imported account preserved; no replacement/demo switch or direct reference-export read. App/API version 0.7.0; assets version 0.7.1.

Full requirements remain open: advanced roster/equipment coverage, complete aura/energy/health and newer reactions, release completeness, broader simulator mappings/rotations, Firefox/accessibility/clean-install and configured-provider acceptance. This pass must not be described as completing every audit section. Browser verification: active account retained 112 owned characters and 20 researched profiles. Confirmed Fanfare numeric input recalculated without blur/mode switching; Furina party scopes and deterministic follow-up showed 300 confirmed stacks / 93% bonus under the actual effective talent. After Astral Mark correction her previously unknown cast-only personal damage became numeric (46,506 for this setup; not Salon/total DPS). External synthetic Fischl result viewer displayed 1,000 iterations, distribution, script and zero failed actions. Narrow 390×844 override produced equal document/client widths of 375 CSS pixels with both viewer and combat inputs open. Override reset. No final browser warnings/errors. Proof: docs/roadmap-refinement-preview.png. No live provider or account replacement occurred.

# Progress

## 2026-10-12 — Milestone 6 completed

Implemented grounded follow-up explanations and refinement while preserving the active imported account. No live AI provider was contacted, no key/model was configured by development tools, no model/simulator was installed, and no reference export was directly opened. All six milestones are now implemented with explicit partial-mechanics and optional-integration limits.

### Explanations and privacy
- Candidate **Ask about** dialog with conversational follow-ups for overview, buffs/targets, defense, reactions, current constellation coverage, missing data and selected trade-offs.
- Server regenerates evidence from validated owned selections and engine results; clients cannot submit fabricated scores/evidence. Responses cannot change rankings.
- Deterministic default works offline without a model. Unknown characters are unranked and explicitly described as missing coverage, not weak characters.
- Optional fixed-loopback Ollama and fixed-HTTPS OpenAI Responses adapters. Both disabled unless server environment configuration is supplied; cloud additionally requires fresh per-reply consent. Local cloud-labelled model names rejected.
- Reviewable minimal evidence includes selected core/candidate quantities, scopes, conditions, confidence and versions; raw exports, full inventory/equipment, credentials and previous chat history excluded. No questions/replies saved to disk; browser history limited to six temporary turns.
- Redirects/proxy inheritance blocked, response size/time/concurrency bounded, cloud response storage disabled, remote error bodies/keys hidden. This does not override provider retention policies.
- Conservative numeric guard and safe deterministic fallback. AI narratives rendered as plain text and labelled semantically unverified; the guard cannot prove sentence accuracy or detect every spelled-out numeric claim.
- Optional setup page explains configuration and boundaries. Live local/cloud service/model compatibility remains unverified; provider tests use mocks.

### Performance, accessibility and updating
- Party-only stat copies remove full-roster copying per candidate. Synthetic 128-character check observed 82.2ms before versus 47.2ms after in one paired run; five later runs ranged 46–56ms, median 51.7ms. This synthetic unprofiled expansion is not a live-account/full-simulation benchmark. Reproduce with tools/benchmark_team_lab.py.
- Bounded process-only caches: two parsed/built account revisions and four recommendation responses, database/WAL/context keyed, copied on return and cleared by import/demo changes.
- 24-result pagination, candidate search and computed-score filtering; global ranks preserved through filters. Details hydrate only when expanded. Removed redundant startup/full-account requests from metadata filtering.
- Skip link preserves current view, focus returns from dialogs, pagination focus persists, result/status announcements avoid announcing a whole large roster, and reduced-motion styles supported.
- Offline bundle hash/count checks, manifest-based runtime numeric filenames, public-data dry runs and reviewed source activation. Same-name unused quest variants reported; canonical key collisions still rejected. Restart/mechanics revalidation required after updates.
- Data-version provenance accompanies comparisons and explanation evidence.

### Verification
- Final pytest suite: **127 passed**, isolated synthetic account storage. Added minimized payload, default-no-network, per-reply cloud consent, mocked adapter protocol/storage, no key leakage, numeric rejection, safe provider error fallback, local-cloud-model rejection, redirect blocking, capacity fallback, invalid questions/candidates/counterfeit scores, unchanged rankings, cache invalidation and updater no-write tests.
- Node syntax checks passed for app.js, inventory.js, workspace.js and explanations.js. No new dependencies. Existing upstream Starlette/HTTPX test-client warning remains harmless.
- Offline integrity check passed for five gzip snapshots, artifact main stats, reaction-level derivative and 129/252/63 catalog counts.
- Real pinned public-data `--dry-run` passed with those same counts and expected Somnia/QuantumCatalyst and Manekin/Manekina gaps. Reported three unused same-name Prized Isshin variants. No activation/file writes or account reads.
- In-app Chromium: imported account active; 24 cards/zero hydrated details initially; 109 candidates across five pages. Computed-score filter returned 15 candidates. Filtered Bennett retained global rank 3 and hydrated its details only when opened.
- Buff follow-up correctly identified actual computed ATK, Pyro bonus and party Noblesse targets; trade-off follow-up warned about different Auto drivers. Furina's unimplemented profile remained explicitly unranked/unknown. Rankings unchanged.
- Provider settings showed local not configured/cloud disabled. Replies used deterministic provider only; summary review worked. Close returned focus to the asking button; keyboard skip link focused the main heading without leaving Settings. Pagination retained button focus.
- Narrow 390×844 scaled surface: document content/viewport both 268 CSS pixels; explanation dialog fit inside it, with internal vertical scroll. Temporary override reset. No final browser error/warning logs. Firefox/screen-reader-specific validation remains manual.
- Proof: docs/milestone-6-preview.png. App retained as deliverable. Final loopback server version 0.6.0; account/reference/simulation outputs remain ignored by Git.

### Remaining limitations
Combat coverage stays at 18 partial profiles. Full aura/health/energy timelines, unlisted effects/newer systems, reaction levels above 90 and many roster profiles are unknown. Optional model/simulator execution requires a separately configured service and has not been verified live. Numeric guards are not semantic validation. Continue by expanding researched coverage or validating an optional integration when the user chooses it; no automatic cloud/paid service is enabled.

## 2026-10-12 — Milestone 5 completed

The user requested the next phase after interrupting the last Phase 4 browser checks. Finished Phase 4 verification and implemented comparisons, browser-local scenarios and guarded optional simulation tooling. The imported account remained active throughout; no replacement, demo switch or direct reference-export read occurred.

### Implemented
- `/api/compare`: two or three distinct owned fourth-slot candidates, same core/goal/conditions, ordered metrics and differences from the first candidate. Unknowns remain null, with driver/coverage warnings and no universal winner claim.
- Shortlist controls, side-by-side direct/personal/core damage, shield/healing/defense and reaction metrics. Mobile comparison rows show both candidate names and values without horizontal page overflow.
- Request invalidation prevents stale comparison exports; late results are ignored. Account replacement/reset clears the shortlist.
- Conservative, low-HP and full-counter presets; up to ten locally named scenarios storing setup only. Loading requires owned core characters and recalculates current builds. No cached account quantities.
- User-triggered minimal comparison JSON download and optional local gcsim draft dialog/export. Seven-character and selected-item mapping; unsupported equipment, extensions, levels >90 or ambiguous talents/builds block export rather than substitute.
- Draft uses artifact-only stat sums, base talents, actual level/ascension/refinement and one assumed setup/attack sequence. No simulator installation, account upload, claimed output or optimized rotation.
- `tools/run_gcsim.py`: optional user-installed CLI adapter with argument arrays, version check, 60s timeout, private ignored outputs, no shell/server/browser/update flags and no overwrite of prior results. Not callable through HTTP.

### Verification
- Final pytest suite: **108 passed**, using isolated synthetic account storage. Added comparison order/deltas, unknowns, duplicate/core/unowned/size rejection, driver warnings, draft stat/talent accounting, unsupported/ambiguous export and private runner-boundary cases.
- Node syntax checks passed for app.js, inventory.js, analysis.js and workspace.js. No dependencies added. The existing upstream Starlette/HTTPX test-client warning remains harmless.
- In-app Chromium browser: selected Bennett/Zhongli, verified side-by-side quantities and their deltas; adding Neuvillette produced an Auto-driver mismatch warning. Scenario saved, loaded, then restored after page refresh with correct 30% HP and custom preset label. Reference preset reset other conditions.
- Current account's simulation draft was correctly blocked for unmapped equipment; no substitutions and no simulator execution. Synthetic supported draft API cases passed. Export downloads and external CLI execution were not performed against the real account.
- Narrow 390×844 test surface: final document/viewport both 375 CSS pixels, with both compared candidates visible per metric. Scenario controls also stayed within width. Temporary viewport override reset.
- No final browser errors/warnings. Final proof: `docs/milestone-5-preview.png`. App retained as a deliverable. Firefox remains a manual verification task.
- Final server version 0.5.0, bound to loopback. Account database/reference export remain ignored by Git. No publication or account transmission beyond localhost.
- One browser-local verification scenario remains available: `Phase 5 verification · low HP`; it contains only core/goal/condition choices.

### Simulation limits and next phase
No gcsim CLI was found on PATH or supplied for this task. The guarded exporter and optional process adapter are implemented, but draft parsing against a real engine, binary compatibility and numeric simulation results remain **unverified**. The app explicitly says draft/not executed and keeps external outputs separate from reference rankings. gcsim remains separately AGPLv3+ licensed. See DATA_SOURCES.md and README.md.

Next: Milestone 6 — optional grounded explanation providers, performance/accessibility refinement and overall stability. Existing explanations are deterministic and make no external AI calls.

## 2026-10-12 — Milestone 4 completed

Expanded the authored layer to `phase4-advanced-v1`, with 18 partial researched profiles. Yelan, Kuki Shinobu, Beidou and Kokomi added. Existing Zhongli/Nahida/Neuvillette passives and Noelle burst/C6 conversion now contribute under explicit conditions.

### Implemented and verified
- Fixed reference HP, confirmed Neuvillette/Marechaussee stacks, counter charges and conditional equipment controls; defaults do not assume max stacks.
- Actual-refinement Jade Cutter/Aqua/Homa baseline HP passives and selected conversion effects; conditional Gilded, Instructor, Tenacity, Mappa, Aqua, Heart of Depth and reaction-bonus interactions.
- Dynamic active-only Yelan ramp, selected C1/C2/C4 effects, separate no-ICD C2 arrows; Kuki EM healing/damage and C2/C4/low-HP conditions; Beidou C1 shield/counter/C6 shred and Raiden trigger restriction; Kokomi negative CRIT/healing passive and no-ICD jellyfish.
- Directional isolated gauge costs, aura tax and available-gauge consumption. Separate per-event transformative/additive/amplifying references; no inferred reaction ownership or application-count totals.
- Pinned numeric reaction level data for 1–90 with exact source SHA-256 and reproducible extraction. Current KQM Overloaded/Superconduct coefficients replace older GO coefficients; discrepancy displayed. Higher levels remain unknown.
- Additive Xingqiu/Beidou mitigation overlap, wearer shield strength, potential healing restrictions and improved numeric damage packages.
- Phase 4 suite: **97 passed**, independently computed reference formulas plus all previous tests. Browser checked different rankings, conditions, new profiles, ramp/gauge presentation and unknowns. Remaining mobile verification completed alongside Phase 5.
- Passive records use no fabricated duration; timed effects keep reviewed source durations. No third-party combat code or new dependencies added.

Eighteen profiles are still partial. Full aura/health/energy timelines, unlisted constellations/equipment/newer systems, reaction levels >90 and many roster profiles remain unsupported. Fixed action counts and conditional assumptions can bias ranking. Source facts, computed results and heuristic preferences remain explicit; no sustained or total simulated DPS claim.

## 2026-10-12 — Milestone 3 completed

The user authorized Phase 3. Replaced illustrative role weights with deterministic account-aware evaluators using 14 partial researched character profiles. The user's imported account was already active during final browser verification and was preserved; no import, replacement, demo switch or direct reference-export read occurred in this phase. Calculations consume the active local account through the app as intended. Automated regression tests exclusively use synthetic fixtures and isolated storage.

### Implemented
- Typed capabilities, effect scopes, scaling, triggers, durations, selected constellation/ascension gates, action components, application streams and individual provenance.
- Baseline stats from actual character/weapon level curves, ascension, artifact main/substats, supported set bonuses and selected passives. No ideal gear substitution; ambiguous/missing builds remain incomplete.
- Active-only, party, party-others, caster, matching-element and one-recipient targeting; HP/DEF/EM eligibility, snapshot capture and nonstacking reviewed effects.
- Selected Bennett, Xingqiu, Xiangling, Fischl, Diona, Sucrose, Kazuha, Nahida, Raiden, Neuvillette and Noelle constellation effects; broader constellation support remains Phase 4. Reviewed C3/C5 talent upgrades and above-10 ambiguity handling.
- Partial expected direct damage with core before/after deltas, actual ATK/HP/DEF/EM scaling, expected CRIT, DEF/RES multipliers and effect expiry. No total simulated DPS claim.
- Potential shield/healing/mitigation quantities, nonstacking shield comparison, uptime weighting and Arlecchino external-healing restriction. No survival-time claim.
- ICD-filtered application opportunities with separate hit/timer counters; trigger compatibility, unknown cadence, reaction possibility and interference labels. No aura/ownership simulation.
- Four distinct ranking goals, owned-only candidates, unranked unsupported profiles, explicit coverage/confidence and fact/calculation/heuristic classification.
- Reference driver and single-element Swirl controls; candidate recipient tables, action-count audit, stats, sources, limitations and source-discrepancy explorer.
- Public pinned artifact main-stat dataset with manifest SHA-256; updater support, existing MIT notices retained. No new dependencies or external account services.

### Verification
- Final pytest suite: **74 passed**. Tests cover investment/refinement sensitivity, independently checked baseline values, ATK/HP/DEF eligibility, scopes/snapshots, selected C0/C6 changes, talent upgrades, nonstacking bonuses, ICD filtering, healing restrictions, mitigation uptime, unknown core/build coverage and distinct modes.
- Node syntax checks passed for app.js, analysis.js and inventory.js. Existing upstream Starlette/HTTPX deprecation warning remains; no runtime dependency changes.
- Restarted the verified Team Lab loopback listener with API version 0.3.0; the imported account persisted.
- In-app Chromium browser verified different damage/defense/reaction rankings, retained core, numeric stats and shield capacity, explicit unknown candidates, driver/Swirl setup, source profile details and 14-profile coverage.
- Browser check found and fixed a request-counter variable shadowing the score formatter. Expanded analysis also exposed a grid intrinsic-width problem; result cards now constrain wide tables to local horizontal scrolling. Final narrow surface: document content width equals viewport width (268 CSS pixels on the scaled 390×844 test surface). Temporary override reset.
- No browser error/warning logs in the final checks. Screenshot: `docs/milestone-3-preview.png`. Firefox-specific checking remains manual.
- Reference export and SQLite database remain ignored by Git. No publication, credential use, account transmission beyond localhost or Windows security changes.

### Limits and next stage
Coverage is 14 **partial** base-kit profiles, not a full-roster combat simulator. Damage packages use fixed action counts and omit reaction damage, energy feasibility, unlisted effects and newer combat systems. Overall/defense/reaction points are documented heuristics, and partial coverage can bias order. Unknown profile/build quantities stay unknown; candidate-specific Auto drivers can differ. See RECOMMENDATION_LOGIC.md and DATA_SOURCES.md for equations, assumptions and source details.

Phase 4 expands verified constellation/passive conditions, application/gauge reasoning, equipment interactions, numeric packages and unsupported roster coverage. App remains running at http://127.0.0.1:8000; launch.cmd starts it later and stop.cmd stops the current instance.

## 2026-10-12 — Milestone 2 completed

The user authorized continuation after Milestone 1. Implemented and verified GOOD inventory import, pinned offline metadata and local account persistence. Development and browser tests used synthetic fixtures only; the real export in `references/` remains unread and untouched. The app is running in demo mode ready for the user's import.

### Implemented
- GOOD versions 1/2/3 shared core parsing, strict field types and bounds, level/ascension validation and levels through 100.
- Characters, weapons and artifacts with preserved exported talents/constellations, refinement, equipment locations, main-stat keys, substat values and unknown extra fields.
- Explicit unknown metadata/stat records, orphan equipment locations and quarantined malformed/duplicate character records. Raw original document and records remain in the private database.
- Equipped-item links, shared Traveler locations and persona duplicate prevention. Multiple weapons or artifacts in one equipped slot remain ambiguous; no equipment substitutions or optimizations.
- 10 MiB header and streaming upload limits, bounded record counts, finite-number and nesting checks, duplicate JSON-property rejection and safe error messages.
- Transactional SQLite persistence, closed connections, active demo switching and five retained local import snapshots. Structural import failures do not replace the active account.
- Same-origin/cross-site write checks, existing loopback binding, trusted hosts, CSP and HTML escaping for imported text.
- Offline catalog with 129 character/Traveler entries, 252 mapped weapons and 63 artifact sets; pinned commit/hash/licence records, original English gzip snapshots and reproducible public-data update script.
- Account import/replacement controls, timestamps, accepted/recognised/unknown/quarantined summary, searchable character/weapon/artifact inventory and 60-item pagination.
- Full metadata roster explorer with owned-only filtering, local talent/passive/constellation source descriptions and visible source coverage mismatches.
- Account-only preview candidates retain the existing four radio modes. Characters lacking a role profile receive very low confidence; investment effects remain explicitly unevaluated.

### Verification
- Final pytest suite: **55 passed**. All API tests isolate storage; they never read or mutate the active account database.
- Covered all three GOOD versions, build/equipment links, C6 preservation, levels 95/100, unknown fields/identifiers, invalid records, duplicate characters, conflicting equipment, orphan locations, Traveler variants, weapon-type mismatch, UTF-8 BOM, optional arrays, JSON syntax, nonfinite/oversized integers, depth/record limits, advertised/chunked/actual upload-size limits, failed replacement rollback, persistence and cross-site import rejection.
- `node --check` passed for app.js, inventory.js and ui.js. No new dependencies were needed; the existing pinned package audit remains applicable.
- In-app Chromium browser imported a 12-character / 12-weapon / 60-artifact synthetic GOOD fixture with zero quarantined records. Build details showed actual fixture talent values, weapon level/refinement and five equipped artifacts with exported substats.
- Weapon/artifact category views and search filters worked. The imported account survived both page refresh and a server process restart.
- Unsupported-version replacement was rejected visibly and kept the prior account. Unknown imported identifiers were retained and shown; HTML-like source/key strings displayed as text with zero injected img/svg elements.
- Two-character account showed two owned core slots, an empty third slot and a clear builder limitation; Inventory remained usable. Owned-only metadata filtering settled to exactly those two characters and refreshed after account changes.
- 61-artifact fixture produced two inventory pages: 60 then 1 item.
- Narrow viewport check found and fixed a timestamp overflow; final rendered content width matched viewport width (268 CSS pixels in the browser's scaled test surface). Temporary override was reset. No browser error/warning logs found during checks. Firefox-specific testing remains manual.
- An initial browser-upload approval review hit a rate limit; retry through the same approval path succeeded. No approval was bypassed.
- Screenshot from the synthetic import: `docs/milestone-2-import.png`. Demo restored after verification; synthetic import snapshots remain locally, outside Git.
- Database and real reference export confirmed ignored by Git. No account data was transmitted outside localhost. No publication or changes to Windows security settings.

### Sources and limits
genshin-db-dist commit `371c228cabc9e182995919e595d67409823a0bbe`; Genshin Optimizer commit `05c370688e1acb500e7eb92e1c737d48150ab595`. Both MIT notices retained. The basic catalog is a pinned upstream snapshot, not a guarantee of every released/current character: Somnia/QuantumCatalyst lack matched metadata and Manekin/Manekina lack canonical GOOD keys. These gaps are displayed. GOOD game version remains unknown, distinct from format and snapshot version.

No derived build stats, numeric weapon/artifact passive effects, validated buff targeting, C6 mechanics, ICD/gauge model or combat simulation is implemented. Source descriptions are displayed, not interpreted as executable mechanics. Actual account investment is preserved and displayed but does not change preview scores yet. The upstream Starlette/HTTPX test-client deprecation warning remains harmless and documented.

### Launch and next stage
Open http://127.0.0.1:8000 and click **Import GOOD file**, or double-click launch.cmd later. The real reference export can be selected manually; no credentials required. stop.cmd stops the local instance. README.md explains replacements, privacy, preserved unknowns and limitations.

Next: Milestone 3 — verified capability/effect schema, account stat foundations, correct buff scope/beneficiaries and auditable evaluators that replace the illustrative preview. Keep unsupported calculations unknown rather than extending arbitrary weights.

## 2026-10-12 — Milestone 1 completed

Implemented a functioning local application in this workspace and initialized Git. No publication or commit was made. Existing `references/` account export was left unread and untouched, and is ignored by Git.

### Working features
- FastAPI API, local static frontend and responsive dark interface.
- 12 synthetic account records with sample levels, constellations, talents, weapon/refinement and artifact set labels.
- Four-slot Team Builder: three editable core slots and a fourth-slot placeholder.
- Search and element filtering, disabled already-selected teammates, API duplicate/unowned validation.
- Four mutually exclusive native radio controls; mode switching retains the core and changes actual backend preview ranking.
- Remaining sample candidates, expandable reasoning, caveats, score breakdown and low-confidence labels.
- Inventory, data/mechanics coverage and settings screens; reset restores the sample core.
- Project-local virtual environment, pinned dependencies, setup/launch/stop scripts and portable root-relative paths.
- AGENTS.md, ROADMAP.md, DATA_SOURCES.md, RECOMMENDATION_LOGIC.md and README.md.

### Verification
- `python -m pytest -q`: **20 passed**, covering API/static assets, input errors, distinct modes, retained core, candidate ownership, explicit unknown calculations, constellation bounds, trusted hosts and launcher behavior.
- `node --check frontend/app.js`: passed.
- `pip check`: no broken requirements.
- Live server startup and readiness verified at http://127.0.0.1:8000; listener checked as 127.0.0.1 only.
- stop.ps1 successfully stopped the development instance; its listener disappeared and the final app was restarted. Both PowerShell scripts passed syntax parsing.
- Codex in-app Chromium browser: page loaded, synthetic core visible, one radio selected, damage/defense/reaction mode reranking observed, core retained, selector disabled duplicates, combined Hydro filter and search selected Neuvillette, reasoning expanded, inventory showed 12 characters, coverage/settings navigation and reset worked.
- Responsive viewport check at 390 × 844: no horizontal overflow; layout uses two-column core/mode cards. Temporary viewport override reset.
- No browser error/warning logs found. Desktop screenshot: `docs/milestone-1-preview.png`.
- PyPI release vulnerability metadata: 24 installed packages checked; no known advisories for final installed versions. The bundled initial pip was updated within this project's venv to 26.2.1 after advisories were found. Audit record: `docs/dependency-audit.json`; rerun with `python tools/audit_dependencies.py` (public package metadata requests only). This is a known-advisory check, not proof of complete security.
- Firefox-specific UI automation was not performed. The browser interface uses standard ES modules, native radio inputs and dialog controls; Firefox remains a manual verification task.
- Tests emit one upstream Starlette deprecation warning about HTTPX's test-client transport. Tests pass; it has no effect on the running application. Migrate test transport when necessary.
- Sandbox loopback/event-loop restrictions caused an initial startup/test hang; tests and local server were rerun successfully with authorized external execution. No Windows security settings changed.

### Boundaries
Preview scores are illustrative and documented, not validated game recommendations. Only 12 sample characters are present. Actual build effects, derived stats, buff scope, ICD/gauge application, constellation mechanics, reaction ownership, team damage and defensive quantities are not calculated. Unsupported quantities remain null/unknown. No import, SQLite account storage, artwork download, full roster, comparison, simulation or AI provider is implemented. Synthetic investment is displayed, never used as evidence of account-aware calculations.

### Sources researched
Current Genshin Optimizer GOOD/gi-schema definitions (versions 1/2/3), genshin-db metadata and distribution options, KQM gauge theory and gcsim's current licence. Licences, URLs, research date and integration gaps are in DATA_SOURCES.md. No external game dataset or combat code was incorporated.

### Launch and next work
Open http://127.0.0.1:8000 now, or double-click launch.cmd later. Use stop.cmd for the current background server. README.md contains setup and troubleshooting.

Stopped at Milestone 1 as requested. Next authorized milestone should implement validated GOOD import, pinned full-roster basic metadata, accurate equipped-item linking and local persistence before account-aware mechanics evaluation.
## 2026-10-12 — Sections 1–21 audited; Section 7 importer reporting refined

The user clarified that “7” refers to Section 7 (GOOD JSON account import), then requested checks against all sections. No new seventh development milestone or character-coverage expansion was implemented. The supplied brief has 21 requirement sections and six milestones. `docs/requirements-audit.md` maps every section to implementation evidence, limitations and unresolved acceptance checks; ROADMAP/AGENTS now clarify this distinction.

- Rechecked upstream GOOD format and character/weapon/artifact schema definitions: versions 1/2/3, optional arrays and existing shared core still match. No source snapshot was activated.
- Found an import reporting gap: accepted record issues and ambiguous equipped-item links were available in item details but absent from the import summary. Account views now derive those diagnostics for existing and new saved imports without changing originals; the summary includes them.
- Added a synthetic regression covering unknown artifact stats, orphan locations, duplicate equipped weapons, diagnostic uniqueness and unchanged records. All automated API tests still isolate storage.
- Final suite: **128 passed** (one existing upstream Starlette/HTTPX deprecation warning). Frontend syntax checks and dependency consistency passed. Offline integrity audit passed all seven bundles with expected catalog counts.
- Restarted the loopback server, preserving the imported account. Browser inventory summary verified GOOD v3, 112 characters, 982 weapons and 1,961 artifacts, all accepted; zero quarantines and no warnings for this account. No import/replacement/demo switch or direct reference-export read occurred. Final browser warning/error log empty.
- Screenshot: `docs/requirements-audit-preview.png`. Diagnostics on problematic synthetic records were verified by the regression test; the live account does not contain those test issues.

Audit conclusion: all sections have been considered, but several are partially implemented. Full executable roster/equipment coverage, current-release completeness, total team damage with energy/aura ownership, actual gcsim execution/result integration, semantic AI guarantees and Firefox/accessibility acceptance remain incomplete or unverified. See the audit for section-level details. App remains at http://127.0.0.1:8000; launch.cmd starts it later. No model/simulator was installed or contacted, paid service enabled, or account sent outside localhost.


## Confidence and artifact baseline correction — 2026-10-12
Replaced the conflated low-confidence badge with goal-specific diagnostics: named build gaps, omitted core/personal damage, unknown coordinated triggers, EM sharing and defensive gaps. Unknown normal drivers no longer lower independently modeled reaction applications. Overall mode now discloses omitted damage terms. Cards show exact reasons and retain partial-model limits. Fixed source-wording variants for unconditional two-piece EM, skill/physical/Geo bonuses, including Flower of Paradise Lost, Gilded Dreams and Wanderer's Troupe. Synthetic regression suite: 166 passed. Existing account preserved. Full-kit coverage still incomplete.

## Roster-wide executable formula calculations — 2026-10-12
Added a separately licensed MIT calculation library at GO commit 05c370688e1acb500e7eb92e1c737d48150ab595. Narrow math/data source fetch verifies 557 Git blobs; no Optimizer application/UI is copied. 127 combat identities now have executable conditional sheets. Build inputs use owned characters and exactly equipped raw stat lines without duplicating base/passive/set stats; ambiguous equipment/talents block. Data explorer and candidate cards open browser-local solo/team formula evaluation, with source-defined conditions and active-member control. No Node runtime is required by users, no HTTP simulator execution and no account replacement.
Reviewed local patches: dynamic list-node lookup; Prototype Amber R1/R5 indexing and recipient-HP adapter; current KQM reaction coefficients/RES; non-extrapolated reaction levels through 100. The upstream port’s newer-reaction placeholders stay unavailable; a separate KQM Lunar/Stellar calculator now evaluates confirmed per-event inputs. See docs/synthetic-formula-verification.json for the actual latest verification counts. Default ranking still has 20 reference action profiles; full aura/energy/HP/snapshot lifecycles and all-mechanics certification remain open.

## KQM Lunar/Stellar formulas and Polestar windows — 2026-10-12
Reviewed the user-supplied KQM Lunar (Luna VI) and Stellar (7.0) guides and all linked formula images. Added five reaction types with separate shared/direct event calculations, 6EM/(2000+EM), special base/reaction/additive/elevation terms, enemy RES and effective elemental CRIT. Shared events use absolute 60/30/5/5 weights after each independent CRIT outcome, rather than sorting averaged contributions. Direct hits exclude the level multiplier, ordinary DMG% and enemy DEF. Unknown modifiers stay unknown. Direct special-reaction formulas in the upstream port that used the ordinary damage pipeline are disabled rather than misreported.
The local calculator exposes these references and a confirmed-application Polestar helper: creation attack excluded, multiple targets deduplicated, completed 4-second windows control buffs, counts cap at 12, empty windows reset. Initial buff and same-frame reset/application ordering remain explicit unknowns. No aura, enabler, automatic ICD, kit-specific modifiers or resource consumption is inferred. Moonsign eligible-caster scaling and caps are independently tested; activation/order is not automatic.
Validation: 213 Python tests passed; 2,218 formula-library finite evaluation probes passed (not combat certification); selected independent damage/scope/equipment checks passed. Offline integrity checks cover 12 bundles. Browser confirmed unknown inputs, finite synthetic event output and invalidation after input changes. Account preserved; no live model/simulator or external account transmission.

Stellar Vortex confirmed-event reference: one local area starts empty; a multi-target creation attack creates only level 1. Two later reactions grow it to level 2 without extending the three-second timer; five later reactions detonate it early without increasing the level-2 damage coefficient. Explosions apply 1U Cryo and open a five-second high-jump opportunity; consumption is not inferred. Simultaneous reset/detonation/creation ordering remains unknown when the sources do not settle it. The UI derives an explicit current/last-explosion level for the isolated formula; it does not infer enablers or contributors.

Final browser evidence: docs/special-reaction-preview.png uses only a synthetic level-90 Ganyu source fixture, 0 EM, 5% CRIT Rate, 88.4% CRIT DMG and explicitly supplied zero special modifiers. One-contributor level-2 Vortex explosion at 10% RES: expected 2,447.50 damage, SD 451.58. This reference does not establish team eligibility. Blank modifiers, input invalidation, completed Polestar windows and timed level-2 Vortex were checked in the UI. At 375px viewport, document and dialog fit without horizontal page overflow; viewport restored. Browser warning/error log empty. Final suite: 213 passed, one existing upstream deprecation warning.

## Rotation recommendation correction and Sections 5/6 increment — 2026-10-13
Root cause: incomplete core action/passive coverage was combined with modeled older-candidate damage, and Auto did not recognize Nefer/Skirk as drivers. Source-backed party-requirements.json now screens composition/field conflicts before partial numeric scores. Pyro is a competing reaction plan for a Hydro-enabled Nefer core; non-Hydro/Cryo additions expose Escoffier/Skirk losses. No arbitrary damage penalty or by-team ranking override was added. An explicit Skirk burst-only mode permits another driver but leaves unsupported Skirk burst damage unknown.
Added four reproducible partial profiles (24 total). Escoffier A4 composition table and C1 Cryo CRIT, Skirk utility Skill level and confirmed Death’s Crossing, Citlali C2 EM/shred and ten initial C1 blades, Vodyanitsa sourced C2/Horn windows, actual Starcaller/Scroll conditions, Azurelight/Finale in the normal-only Skirk reference and Symphonist unconditional/off-field ATK are evaluated. Remaining C6/resource/rotation effects remain declared unknown. No ideal gear or account changes.
Added a supplied-event gauge ledger with tax/decay/refresh, ordered directional consumption, ordinary trigger attribution and per-target ICD/aura state. Unsupported coexistence poisons the target state. Lunar-Bloom creator is distinguished from direct damage ownership. This ledger is separate from default-ranking action assumptions; it is not a complete character rotation generator.
Synthetic-only eight-case report: docs/rotation-synergy-verification.json. Both supplied cores are tested in all four goals. Live UI verified Nahida first for Nefer/Lauma/Columbina; Pyro moves to conflict group. Skirk remains driver; compatible supports precede off-element and competing-driver alternatives. Confirmed C2/item states change actual estimates. The imported account was preserved. Sections 5 and 6 remain partial; exact remaining acceptance work is in docs/sections-5-6-acceptance.md.

Final verification for the 2026-10-13 increment: 247 tests passed (one existing upstream Starlette warning), all frontend modules passed syntax checks, 14 integrity bundles passed, and eight synthetic core/mode cases passed. Browser confirmed source controls, conditional item score changes, explicit Skirk burst-only alternatives, missing burst damage remaining unknown, and numeric Citlali shield coverage. Sustained Pyro is distinguished from setup-only/unknown Pyro schedules; no whole-element rate is fabricated. Vodyanitsa healing remains unknown. Active account preserved. Private browser screenshots are ignored under .tmp; public verification reports contain synthetic data only.


## 2026-10-13 validation and temporal-effect continuation
- Added a pinned-source extraction comparator: 51,511 numeric comparisons agree; 2,200 growth-curve entries included. GO repeated-hit columns are mapped numerically, not assumed to share DB indices. Traveler normal persona and noncombat identities remain explicit exclusions.
- Added a synthetic formula matrix across every C0–C6/talent 1–10 combination, individual source-condition states at every constellation, R1–R5 equipment conditions and 1–4-piece set thresholds. Evaluation is not combat certification.
- Fixed component-order charge consumption and per-character budget resets: one party-wide caster/effect pool follows reference hit times. Ambiguous simultaneous actors omit the contribution and reduce confidence.
- Added activation-time, half-open expiry and cast-time snapshot capture; future buffs cannot retroactively snapshot. Independent lifecycle numeric tests and source-checker disagreement tests added.
- requirements-audit.md now begins with explicit complete/outstanding bullet lists. Full-roster automatic mechanics and independent all-effect certification remain open.

Reviewed source omissions: the four Prayer artifact sheets register no affliction-duration effect; Scroll has no 2-piece energy event implementation. Owned formula inputs/UI now expose these warnings rather than treating finite surrounding formulas as equipment certification.

Final 2026-10-13 validation evidence: 22,223 synthetic formula evaluations passed, covering 127 combat identities/C0–C6/coupled talent levels 1–10 and all individual source conditions at talent 9, 253 weapons/R1–R5 and conditions, 63 sets/1–4-piece thresholds and conditions. 262 pytest tests and eight ranking scenario checks passed. These are evaluation/regression checks, not all-effects independent certification. Runtime v0.10.2.

Chromium smoke check: v0.10.2 displays the shared-pool control text and the equipped Citlali Scroll energy omission warning. No console warnings/errors. Active account remains unchanged. Screenshot evidence is ignored in .tmp/equipment-validation-warning.png; public reports contain only synthetic/public values.


2026-10-13: Added v0.10.3 read-only owned-party energy editor/API, reviewed event bindings and source-pinned energy rules. Standard tables and Amber/Favonius every refinement pass 3,490 independent checks; full regression suite 295 passed. Validation exposed and remediated delayed consumption, latest-caster healing overwrite, cooldown/field gates, fractional-pickup and unknown-initial-state errors. Complete automatic rotations/all-effects certification remains open.

Chromium acceptance: the finished energy editor rejects underfunded bursts and fractional confirmed pickups with clear feedback, and credits six energy only to the equipped Scroll wearer after a confirmed Nightsoul Burst. No console warnings/errors. Screenshot .tmp/rotation-energy-preview.png is ignored because it shows the active account. Account snapshot unchanged.


2026-10-13 full-kit acceptance check: all 127 combat identities have explicit named-talent/passive, attack, C1–C6 and rotation acceptance requirements. No full-kit approvals exist (0/127). Hashed implementation/tests/oracles, reviewed sources and a game version are required; finite-only or changed/private evidence cannot certify completion. This safeguard is not new combat-kit implementation. Report docs/character-kit-coverage.json; pinned manifest data/mechanics/kit-validation.json. 299 pytest tests and sixteen bundle checks pass. Runtime v0.10.4. Full-kit/rotation implementation remains outstanding.


## Xiangling shared-clock implementation — 2026-10-16 (v0.11.0)

Complete and tested in this increment:
- A bounded chronological combat clock with explicit input, snapshot and hit phases; incremental target-local aura/ICD state can receive events from action adapters.
- Xiangling Guoba and burst action generation, supplied normal/charged/plunge contacts, field/animation checks, cooldown start offsets, delayed burst energy consumption, supplied pickups/refunds and repeat-cast readiness.
- Guoba four-breath reference schedule, every-hit application, independent snapshot, particle generation with killing-hit exclusion; collection is a separate confirmed event.
- Opening burst swings separated from Pyronado: shared standard ICD for the swings, no ICD on accepted Pyronado contacts, per-target contact lockout, delayed snapshot, dynamic direct/enemy modifiers and live transformative EM.
- C1 target-local shred/refresh after Guoba damage, C2 delayed untagged dynamic explosion, C3/C5 talent upgrades, C4 duration, C6 party bonus with the third-swing/Pyronado distinction; explicit A4 pepper pickup and A1 range metadata.
- Read-only actual-build API, explicit synthetic reference mode, server-derived support magnitudes with confirmed windows, unknown totals for unresolved contributions and source snapshot-boundary disagreement.
- Recommendation reference integration: separate Guoba/opening-swing/Pyronado hit schedules and snapshot times, C1/C6 effects, and corrected application streams. This improves the existing reference ranking; it does not introduce full-party simulated DPS.
- Interactive Xiangling timeline editor accessible from Data & Mechanics and result cards involving Xiangling: actions, contacts, confirmed applications, support windows, hit/application/reaction rows and resource/snapshot logs.
- Validation: 345 pytest cases pass, including 46 Xiangling cases with literal independent numeric/behavioral expectations; 17 pinned bundles pass. Account data is unchanged. Browser visual/interaction verification remains blocked by the browser tool's refusal to open existing generated error-page tabs; frontend module syntax passes.

Outstanding (not certified complete):
- Automatic full-party action adapters, optimal rotation search, movement/cancels/hitlag, exact contact counts, stamina regeneration, normal-sequence/infusion generation and automatic pickup travel.
- Guoba Swirl bindings, target propagation/area overlap, enemy shields and unsupported coexistence/newer reaction lifecycles. Unknown reaction state or multi-target Overloaded overlap prevents a claimed complete total.
- Automatic all-equipment trigger/refresh/resource lifecycles and independent validation of every item interaction; supplied effect windows are not inferred uptime.
- Snapshot timing at buff boundaries: KQM reports approximately frame 46; the inspected gcsim reference uses frame 56. A relevant buff edge within that interval marks the result unknown.
- Full-kit acceptance remains 0/127: the supported Xiangling vertical slice has real end-to-end code and tests, but the above gaps prevent comprehensive kit/rotation certification. Sections 5/6 remain partial.

Details and source provenance: docs/xiangling-timeline-acceptance.md, backend/combat_clock.py, backend/xiangling_timeline.py, data/mechanics/xiangling-timeline.json and tests/test_xiangling_timeline.py.


### Browser recheck — 2026-10-16

The earlier browser-verification blocker is resolved. A fresh in-app browser tab successfully loaded the running v0.11.0 application. Verified the Data & Mechanics timeline launcher, actual equipped Xiangling result, explicit synthetic-reference switching, Bennett support selection/window editing, calculation refresh, normal attack and C2 rows, action addition/removal, insufficient-energy warning and rejection log, and dialog scrolling/rendering. Synthetic reference totals were 64,868 without the support window, 112,277 with Bennett active from 0–2s, and 64,868 with Bennett starting at 2s after snapshot capture. These are this synthetic setup's modeled values, not in-game damage certification. The early buff remains captured after expiry; the late buff is excluded. No account replacement/import or equipment change occurred. Screenshots are ignored local evidence in .tmp/xiangling-browser-verified.jpg and .tmp/xiangling-browser-result.jpg. This closes the listed in-app browser interaction blocker only; outstanding mechanics and comprehensive full-kit acceptance are unchanged.


## Nine-character shared party timeline — 2026-10-16 (v0.12.0)

The request is **not fully completed**. All nine now have a supplied-contact API/editor and selected executable resource/effect bindings, but automatic complete rotations and their default-ranking integration remain open. Full-kit acceptance stays **0/127**, and all nine remain partial.

Complete in this increment:
- Shared finite pools, read-only actual/synthetic builds, server-owned talent parameter bindings, separate ordinary/Lunar/Stellar damage paths and visible unknowns.
- Selected Nefer/Lauma/Columbina shared-resource gates, Nahida mark/EM behavior, Mualani/Mavuika resources, Sandrone/Odette Stellar conditions and Yae summon/charge behavior, with scope/constellation/consumption regressions.
- Interactive party editor, synthetic example and in-app browser interaction checks; active account unchanged.
- 407 pytest cases, 18 integrity bundles, eight ranking scenarios and frontend syntax checks pass. These checks do not certify full kits.

Outstanding:
- Full automatic timings, cancels/snapshots/geometry, complete aura/ownership/HP/resource simulation and all item activation lifecycles.
- Complete independent talent/passive/C1–C6 interaction acceptance for each requested character.
- Fully verified default recommendation ranking from these shared rotations; current scores retain the existing partial reference model.
- Per-character details, known source disagreements and evidence: docs/party-timeline-acceptance.md and docs/party-timeline-verification.json.

## Release preparation

Verified the line-ending difference behind the bundle failures and aligned
the manifests with committed LF bytes. Added a cached-source rejection test,
dependency checks and security documentation. No ranking rules changed.
