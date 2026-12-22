# Data sources and licences

Research/update date: 2026-10-12. Milestones 2–3 integrate pinned public metadata, GOOD identifiers and artifact main-stat tables. No third-party combat/simulation code is included. `data/sample_account_good.json` is the synthetic numeric demo, built from the same 12-character fixture as tests. The earlier sample character labels are historical fixtures; runtime roles now derive from structured capability records. Imported account game version remains unknown: GOOD has a format version, not a game-version guarantee.

## GOOD / Genshin Optimizer
- Section 7 audit on 2026-10-12 rechecked the live upstream GOOD/character/weapon/artifact definitions linked below: versions 1/2/3 and optional arrays remain supported. No snapshot was activated or account data transmitted during this public-source review.
- Repository: https://github.com/frzyc/genshin-optimizer
- Format definition: https://github.com/frzyc/genshin-optimizer/blob/master/libs/gi/good/src/schemas/good-format.ts
- Character schema: https://github.com/frzyc/genshin-optimizer/blob/master/libs/gi/schema/src/character/schema.ts
- Weapon schema: https://github.com/frzyc/genshin-optimizer/blob/master/libs/gi/schema/src/weapon/schema.ts
- Artifact schema: https://github.com/frzyc/genshin-optimizer/blob/master/libs/gi/schema/src/artifact.ts
- Licence: MIT (upstream LICENSE inspected).
- Integrated commit: `05c370688e1acb500e7eb92e1c737d48150ab595` on master. Identifier source snapshots and upstream MIT notice are retained in `data/game/`.
- Findings: `gi-good` now reexports `gi-schema`. Top level requires format GOOD, string source and version 1, 2 or 3; characters/artifacts/weapons arrays are optional. Character records include key, level, ascension, constellation and talent object (`auto`, `skill`, `burst`). Current character schema permits levels through 100; weapons through 90. Equipment uses location keys. Upstream parsers sometimes clamp/default values; our importer should report anomalies and preserve originals rather than silently normalize them.
- Integration: strict Python implementation of the shared versions 1/2/3 core, with original extension fields retained. Numeric strings/booleans are not silently coerced. Malformed records are quarantined instead of clamped or substituted. Missing optional arrays are explicitly reported as empty for replacement imports. GOOD Traveler element keys map to shared `Traveler` equipment location. `tests/fixtures/synthetic-good-v3.json` is an explicitly synthetic GOOD fixture; original sample build labels remain internal JSON.

## genshin-db
- Repository: https://github.com/theBowja/genshin-db
- Distribution: https://github.com/theBowja/genshin-db-dist
- Licence: MIT (upstream LICENSE inspected). Game text and artwork retain their respective owners' rights; inspect notices and avoid assuming library licensing grants artwork rights.
- Integrated distribution commit: `371c228cabc9e182995919e595d67409823a0bbe` on genshin-db-dist main. Five English gzip snapshots (characters, weapons, artifacts, talents and constellations), licence notice, SHA-256 digests and source version are retained in `data/game/`. Normalized index: `data/game/catalog.json`.
- Findings: structured identities, talents, constellations, weapons and artifact descriptions; searching and smaller language-specific distributions available. README describes current coverage, but a claimed version is not a verified coverage audit. Pin and enumerate actual data at Milestone 2.
- Gap: text and metadata do not provide complete machine-readable buff targeting, ICD, gauges or interaction conditions. Separate advanced mechanics layer required.
- Integration: offline metadata index with 129 character/Traveler entries, 252 weapons and 63 artifact sets; source talent/passive/constellation descriptions are readable locally. Canonical keys are joined using exact normalized names, with special Traveler handling. No fuzzy guessing. Update script fails on name collisions or large coverage regressions.
- Coverage discrepancies: GOOD keys Somnia and QuantumCatalyst have no matching metadata; genshin-db Manekin/Manekina have no matching GOOD keys. These are exposed in the explorer and unknown imports remain visible. Traveler variants derive identity/weapon metadata from Aether and element from canonical GOOD keys; missing variant talent descriptions remain null. The snapshot contains release-version annotations, but release status and full current-game completeness are not independently verified.

## KQM Theorycrafting Library
- https://library.keqingmains.com/
- https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory
- Inspected: gauge theory reference on 2026-10-12; includes aura, gauge consumption and reaction subtleties.
- Licence: content reuse permission not established in this milestone. Link to research, do not bulk copy pages; check terms before extraction.
- Integration at Milestone 3: manually authored factual capability/application records and links to individual research sources. No bulk page extraction or third-party combat code. Hit counts and score weights are explicitly separate assumptions.

## gcsim
- https://github.com/genshinsim/gcsim
- https://github.com/genshinsim/gcsim/blob/main/LICENSE
- Current licence: AGPLv3 or later effective 2026-09-19; upstream states releases through v2.47.2 were MIT. Reviewed main licence on 2026-10-12.
- Integration: none. Future optional executable adapter, with separate review of distribution and combined-work obligations. Process separation alone is not a blanket licence exemption.

## Application dependencies
Runtime: FastAPI (MIT), Uvicorn (BSD-3-Clause); tests: pytest (MIT), HTTPX (BSD-3-Clause). Exact installed versions including transitives are in requirements-lock.txt. Framework licences do not replace game-data or asset licensing. No telemetry exporter, collector, instrumentation or paid API is configured. A dependency audit is recorded separately in PROGRESS.md; current security status cannot be guaranteed by a version pin.

## Update approach
Run `.venv/Scripts/python.exe tools/update_game_data.py` to rebuild the pinned baseline. Supply full reviewed hashes with `--db-commit` and `--good-commit` for a new snapshot. The updater downloads only public source files, retains hashes/licences, checks coverage and atomically activates its catalog. It never opens the account directory. Review count/mismatch changes and rerun tests before distributing a new snapshot. Runtime numeric readers follow manifest commit filenames; upgrading still requires reviewing identifiers/parameter semantics and regenerating/revalidating the authored mechanics layer. Mechanics changes require individual source verification and regression tests; unknown new mechanics remain unknown. Normal app use has no metadata or AI network requests.


## Phase 3 numerical and researched mechanics — 2026-10-12
Artifact main-stat data comes from the same pinned Genshin Optimizer commit, `libs/gi/stats/Data/Artifacts/artifact_main.json`, saved as `data/game/artifact-main-05c37068.json`. Its SHA-256 and source path are now in the catalog manifest, and the public-data updater retains it. Character/weapon growth curves and numeric talent parameters use the existing pinned genshin-db snapshots; both upstream MIT notices remain bundled.

`data/mechanics/phase3.json` is an authored structured dataset with source URL, verification date, game-version unknown, triggers, scope, duration, scaling dispatch and limitations per ability/component/stream. `tools/create_phase3_mechanics.py` reproduces it from authored facts and pinned talent-upgrade descriptions. No KQM implementation code was copied. Primary research includes [KQM damage formula](https://library.keqingmains.com/damage/), [ICD research](https://library.keqingmains.com/combat-mechanics/internal-cooldown), [snapshot research](https://library.keqingmains.com/combat-mechanics/snapshot-and-dynamic), individual character TCL pages, [Kazuha guide](https://keqingmains.com/kazuha/) and [Raiden TCL](https://library.keqingmains.com/raiden/). Individual exact links are retained in the dataset and candidate details.

Fourteen partial base-kit profiles are integrated. Source facts, computed quantities and assumed action counts/score weights remain distinct. Bennett C6's all-weapon Pyro bonus versus melee-only descriptive wording is recorded as a source discrepancy; infusion remains melee-only and is not simulated. Contemporary unlisted passives, reactions and Hexerei systems are explicitly excluded. A verification date does not establish complete current-game support.


## Phase 4 research and numeric provenance — 2026-10-12
The historical Phase 4 layer is `data/mechanics/phase4.json`, reproduced by `tools/create_phase4_mechanics.py`. Current runtime uses supports.json as described below. New primary references: [Yelan TCL](https://library.keqingmains.com/characters/hydro/yelan), [Yelan ICD guide](https://keqingmains.com/yelan/), [Kuki Shinobu TCL](https://library.keqingmains.com/characters/electro/kuki-shinobu), [Beidou TCL](https://library.keqingmains.com/characters/electro/beidou), [Kokomi TCL](https://library.keqingmains.com/characters/hydro/sangonomiya-kokomi), plus existing individual character research.

[KQM shield research](https://library.keqingmains.com/combat-mechanics/damage/shields) establishes additive Xingqiu/Beidou reduction, and [Raiden research](https://keqingmains.com/raiden/) documents Stormbreaker trigger incompatibility. [Transformative](https://library.keqingmains.com/combat-mechanics/elemental-effects/transformative-reactions), [additive](https://library.keqingmains.com/combat-mechanics/elemental-effects/additive-reactions) and [amplifying](https://library.keqingmains.com/combat-mechanics/elemental-effects/amplifying-reactions) references provide formulas. Isolated aura tax/cost/lifetime reasoning uses the existing gauge reference. Source facts are authored, not bulk copied; assumptions remain separate.

`data/game/reaction-level-05c37068.json` contains numeric level-1–90 constants only, derived from the pinned GO `libs/gi/formula/src/data/common/reaction.ts`. Exact original payload SHA-256 and source URL are retained, and the catalog records the source hash. `tools/public_numeric_data.py` extracts the numeric array without importing/executing TypeScript; the updater retains this derivative. The existing GO MIT notice applies to this data source. The source has older Overloaded/Superconduct coefficients; current KQM coefficients (2.75/1.5) are used separately and the discrepancy is documented. Higher-level reaction constants remain unknown.

## Phase 5 optional simulation boundary — 2026-10-12
The gcsim executable is **not bundled, downloaded, installed or invoked during development**. A reviewed limited mapping creates local draft configs using actual artifact-only values and base talents; ambiguous/unsupported builds are blocked. Official [config guide](https://docs.gcsim.app/guides/understanding_config_files/) and [config reference](https://docs.gcsim.app/reference/config/) informed the authored exporter. Draft cast order and 15 driver attacks are explicit assumptions, not a validated optimized rotation.

`tools/run_gcsim.py` is an optional process adapter for a user-installed CLI, following [official CLI flags](https://docs.gcsim.app/reference/cli/). It uses fixed argument arrays, no shell/server/update/browser flags, 60-second process limits, private ignored output, version metadata and JSON-result checks. It cannot execute through an HTTP endpoint. gcsim remains a separate AGPLv3+ project; no engine code was copied and no licence exemption from process separation is asserted. External binary/version compatibility and actual simulations remain unverified until a CLI is supplied.


## Phase 6 explanation providers and update integrity — 2026-10-12
Authored deterministic replies consume server-calculated evidence; they do not parse raw game prose or invent scores. Optional provider protocols were checked against [OpenAI text generation](https://developers.openai.com/api/docs/guides/text), [Responses storage/migration](https://developers.openai.com/api/docs/guides/migrate-to-responses?api-mode=responses) and [Ollama chat API](https://docs.ollama.com/api/chat). No SDK dependency, model download or live provider call was added. Provider tests mock responses; service/model compatibility remains unverified here.

The OpenAI adapter uses a fixed HTTPS Responses endpoint, `store: false`, bounded output, server-side key/model configuration, explicit enablement and fresh per-reply consent. This storage flag does not override provider retention policies. The Ollama adapter uses fixed loopback and rejects cloud-labelled models; the user controls their local service. Both reject redirects, disable inherited proxies, bound concurrency/response size/time and expose no remote error bodies. Summaries include selected core/candidate results and conditions, excluding raw exports, inventory/equipment records, credentials and chat history. AI text has a conservative numeric check but no semantic correctness guarantee; it is displayed as unverified and never changes calculations.

`tools/check_game_data.py` verifies offline snapshot and numeric-data hashes against the manifest, plus catalog counts. Runtime numeric filenames now follow manifest source commits. Public updater dry runs do not write/activate files; new source commits need explicit reviewed activation. Three same-name Prized Isshin quest variants are unused by canonical GOOD keys and reported as unused collisions; canonical collisions still block activation. No source is guessed. Restart and mechanic revalidation are required after activation; an integrity check is not a game-version or release-completeness claim.

## Roadmap refinement sources and validation
Runtime supports.json extends phase4.json reproducibly through tools/extend_support_mechanics.py. New reviewed partial sources: https://library.keqingmains.com/characters/anemo/jean and https://library.keqingmains.com/characters/hydro/furina ; additive incoming/outgoing healing formula: https://library.keqingmains.com/combat-mechanics/damage/healing . These additions do not establish complete profile coverage or a verified game version.

Official gcsim v2.48.8 asset source: https://github.com/genshinsim/gcsim/releases/tag/v2.48.8 . Windows amd64 CLI SHA-256 e8017c594cc5f887bf4b0a2d64d679488f0f5ca558c378b83938bbbe894d6dae, 37,094,400 bytes; engine commit 1f9c1f2e9698239a24b44e38a21358a00fd16bff. License asset SHA-256 bdef457104e8696158ed0f1bf4c165602b8f5db72d6c2f9bf564f21ee90a1906. Both retained in ignored .tmp/gcsim-v2.48.8. Separate AGPLv3+ external process; no engine code copied into Team Lab. No installer, autoupdater or server flags executed. Official config documentation: https://docs.gcsim.app/guides/understanding_config_files/ .

Synthetic-only checks: docs/gcsim-reference-check.json and docs/gcsim-comparison-check.json. Result reader derives its schema-4.2 support from observed official engine output, with strict validation and an explicit authenticity warning. Version support does not authenticate uploaded files or imply every mechanic is correct.

Astral Mark correction: pinned upstream artifact util and database manager compute main/substat values without astralMark; it is retained inventory metadata. Primary paths: https://github.com/frzyc/genshin-optimizer/blob/05c370688e1acb500e7eb92e1c737d48150ab595/libs/gi/util/src/artifact/artifact.ts and https://github.com/frzyc/genshin-optimizer/blob/05c370688e1acb500e7eb92e1c737d48150ab595/libs/gi/db/src/Database/DataManagers/ArtifactDataManager.ts . Team Lab previously blocked marked builds under an incorrect stat-modifier assumption; that block and corresponding simulation guard are removed. Zero-valued empty-key substats are schema-supported placeholders; nonzero unidentified stats remain unknown. No upstream code copied.

## Broad registry and reaction data pass
Pinned gcsim public identity tables: ui/packages/editor/src/language/names/{character,weapon,artifact}.dm.json at commit 1f9c1f2e9698239a24b44e38a21358a00fd16bff. Derived facts in engine-registry.json include source SHA-256 values and local synthetic constructor acceptance for 118 characters, 244 weapons, 55 sets at level 100/C6. No engine source code copied; upstream license retained in data/game/gcsim-LICENSE.txt. Build-only exports are distinct from reviewed action scripts. Unmapped identifiers remain visible.

reaction-extended.json contains numeric player reaction constants through 100, extracted without evaluating Go from https://github.com/genshinsim/gcsim/blob/1f9c1f2e9698239a24b44e38a21358a00fd16bff/pkg/core/combat/reaction.dm.go . The accessor in pkg/core/combat/reaction.go was reviewed: level minus one, clamped at index 99. Shared levels 1–90 match pinned GO exactly. Level 95 = 1561.468 and level 100 = 1674.8092. No extrapolation. Crystallize values remain pinned GO 1–90. Current KQM transformative formula supports Shatter coefficient 3 and a single Electro-Charged tick coefficient 2; tick count/ownership is not inferred.

Aura uptime percentages were verified against pinned pkg/agg/aura/aura.go (duration ratio multiplied by 100). External reaction source statistics represent trigger attribution; they do not establish exclusive damage ownership for multi-contributor Lunar systems.

All ten bundles are checked by tools/check_game_data.py. Updater dry run preserved source counts/gaps and did not activate data. Current-release completeness still requires independent roster verification; a 129-entry catalog and an accepted constructor are not release evidence.

Two-piece baseline parsing correction (2026-10-12): recognize the pinned catalog's exact “Increases Elemental Mastery by 80.” wording, plus unconditional skill/physical/Geo wording variants. Flower of Paradise Lost EM independently cross-checked with https://library.keqingmains.com/equipment/artifacts . This does not implement its four-piece reaction bonus or new conditional set effects.

## Licensed executable formula library
Genshin Optimizer MIT math/data libraries only, pinned to 05c370688e1acb500e7eb92e1c737d48150ab595. tools/vendor_formula_library.py verifies each fetched source against its Git blob; data/mechanics/formula-library.json records source/bundle/bridge/patch hashes. tools/build_formula_library.mjs builds a self-contained 1.5 MB browser module; frontend/vendor/genshin-optimizer-LICENSE.txt retains attribution. User operation is entirely offline after the app is installed. Developer-only build dependencies are pinned esbuild 0.28.2 and fflate 0.8.2 under ignored .tmp.
The library is not assumed correct wholesale. tools/formula-patches.json records reviewed fixes; tools/formula_bridge.ts includes the Prototype Amber recipient-HP adapter verified against https://library.keqingmains.com/evidence/equipment/weapons . Current transformative coefficients and RES follow https://library.keqingmains.com/combat-mechanics/elemental-effects/transformative-reactions ; levels use our pinned gcsim literal constants. Upstream Lunar/Stellar placeholder and incorrectly ordinary-DMG direct formulas are disabled by the reviewed special-sheet-gaps.json. A separate KQM reference implementation handles those reaction types with explicitly supplied contributors, scaling and modifiers. Source records are not independently verified release-completeness evidence.

## Independent Lunar/Stellar references
[KQM Lunar Reaction Guide](https://keqingmains.com/misc/lunar/) (Luna VI) and [KQM Stellar Glimmer Reaction Guide](https://keqingmains.com/misc/stellar/) (7.0), reviewed 2026-10-12. Exact formula-image URLs, guide versions and verification dates are retained in data/mechanics/special-reactions.json; catalog records its SHA-256. Equations were transcribed and independently implemented, not copied guide images or engine code. Independent contributor CRIT before ranking is corroborated by pinned gcsim pkg/reactable/lunarcharged.go. The Polestar helper implements the documented confirmed application windows; unspecified initial buff and same-frame event ordering stay unknown. These guide versions do not certify current-release roster completeness. Special source-port exclusions are hash-pinned in the formula manifest.

Stellar Vortex confirmed-event reference: one local area starts empty; a multi-target creation attack creates only level 1. Two later reactions grow it to level 2 without extending the three-second timer; five later reactions detonate it early without increasing the level-2 damage coefficient. Explosions apply 1U Cryo and open a five-second high-jump opportunity; consumption is not inferred. Simultaneous reset/detonation/creation ordering remains unknown when the sources do not settle it. The UI derives an explicit current/last-explosion level for the isolated formula; it does not infer enablers or contributors.

## Composition and support research — 2026-10-13
[KQM Nefer](https://keqingmains.com/q/nefer-quickguide/), [Skirk](https://keqingmains.com/q/skirk-quickguide/), [Escoffier](https://keqingmains.com/q/escoffier-quickguide/) and [Citlali](https://keqingmains.com/q/citlali-quickguide/) support the reviewed driver, passive, composition and buff facts. Escoffier Inspiration-Immersed Seasoning is A4: 5/10/15/55% for 1/2/3/4 Hydro/Cryo party members. Skirk’s Hydro/Cryo teammate hits are a distinct activation requirement; element alone does not create Death’s Crossing. Citlali C2’s extra shred is Pyro/Hydro, not Cryo. Source narrative is linked and authored facts are reproduced by extend_support_mechanics.py.
Vodyanitsa terms use the independently pinned MIT GO Vodyanitsa.ts and matching public talent arrays at commit 05c370688e1acb500e7eb92e1c737d48150ab595. This is reviewed source implementation evidence, not independent KQM or release-completeness validation. Item facts use the same pinned metadata/formula bank: Starcaller’s Watch, Scroll of the Hero of Cinder City, Azurelight, Finale of the Deep Galleries and Symphonist of Scents. The reviewed supports/party-rule hashes are now pinned in the catalog; metadata updates preserve those independent pins.
[KQM gauge theory](https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory) supplies tax, decay and refresh rules. Pyro refresh updates decay when it changes gauge; other aura refresh preserves the first decay rate. Directional Bloom facts use the existing reviewed table. Unimplemented coexistence is explicitly unknown; no reaction engine code was copied.


2026-10-13 numeric cross-check: tools/verify_source_parameters.py compares pinned genshin-db numeric extracts with the SHA-checked Optimizer allStat_gen.json. 51,511 comparisons agree, including 2,200 growth-curve entries. GO may expand repeated hits/reorder columns; matching columns are recorded without certifying semantic bindings. Both are game-data extraction pipelines, not independent gameplay observations. Both Traveler Skill/Burst personas are compared; DB normal-attack persona is unspecified. Per-effect independent validation remains outstanding. Reports contain public/synthetic data only.

Reviewed source omissions: the four Prayer artifact sheets register no affliction-duration effect; Scroll has no 2-piece energy event implementation. Owned formula inputs/UI now expose these warnings rather than treating finite surrounding formulas as equipment certification.


2026-10-13: Energy v1 rules reference KQM energy tables and equipment evidence plus pinned genshin-db descriptions. Prototype Amber healing uses latest-caster overwrite. Exile nominal ticks are subject to documented first-tick delay/hitlag; exact frame timing is not fabricated. energy-rules.json is SHA-pinned in the catalog and preserved independently during metadata updates. Public/synthetic verification report: docs/energy-reference-verification.json.


2026-10-13 full-kit acceptance check: all 127 combat identities have explicit named-talent/passive, attack, C1–C6 and rotation acceptance requirements. No full-kit approvals exist (0/127). Hashed implementation/tests/oracles, reviewed sources and a game version are required; finite-only or changed/private evidence cannot certify completion. This safeguard is not new combat-kit implementation. Report docs/character-kit-coverage.json; pinned manifest data/mechanics/kit-validation.json. 299 pytest tests and sixteen bundle checks pass. Runtime v0.10.4. Full-kit/rotation implementation remains outstanding.


### Xiangling timeline research — reviewed 2026-10-16
Primary character mechanics: https://library.keqingmains.com/characters/pyro/xiangling ; guide: https://keqingmains.com/xiangling/ ; snapshot distinctions: https://library.keqingmains.com/combat-mechanics/snapshot-and-dynamic . Literal values and nominal schedules are isolated in data/mechanics/xiangling-timeline.json, independently SHA-pinned in the catalog; metadata updates preserve that pin. Coefficients remain from the existing pinned genshin-db talent arrays.
The public gcsim Xiangling burst/Guoba reference files were inspected for contact scheduling and gadget lifetime facts; no gcsim implementation code was incorporated and no simulator is invoked. Its 56-frame snapshot differs from KQM's approximate 46-frame observation. This discrepancy is explicit, and boundary-sensitive buff timing produces an unknown total. 73-frame rotating contacts and 8/11 contact counts are nominal reference assumptions, not geometry-derived guarantees. No current game version is invented.


### Nine-character contact timeline — 2026-10-16
The catalog pins data/mechanics/party-timeline.json independently. Parameter identities resolve through the existing pinned genshin-db bank; current KQM character pages and the existing Lunar/Stellar formula references establish selected scopes and categories. Official gcsim source at 4eda9fc5f818d7a742f2a967f38fbbde6db84303 was inspected only for mechanical facts (including pkg/core/player/verdantdew.go and selected character files); no simulator code was incorporated. The existing MIT formula library/license is unchanged. Source disagreements, absent timing findings and implementation gaps are listed in docs/party-timeline-acceptance.md. This is not current-release or full-kit certification.

## Checkout integrity

The catalogue and formula manifests pin ten files using their committed LF
bytes. Each former digest matched the same file with CRLF line endings.
The change covers the registry, reaction tables, crystallize levels, party
and Xiangling timelines, special reactions, supports, bridge and patch list.
The offline checker still compares raw bytes. Historical verification reports
describe the original runs. Reassess the source before changing any pin.
The vendor fetcher requires the approved commit, exact file set and SHA-256
for each file, including cached inputs. Git object IDs provide a second check.
