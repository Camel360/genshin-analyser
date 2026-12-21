# Roadmap

The brief's numbered sections are requirements, distinct from the six development milestones. Section 7 is GOOD import, already implemented in Milestone 2. See [the all-section audit](docs/requirements-audit.md) for evidence and remaining acceptance gaps. Stage labels below describe bounded implementations; they do not mean every requirement is fully supported.

## Milestone 1 — complete and verified
- FastAPI server and static responsive frontend.
- Synthetic account with 12 characters and sample equipment labels.
- Four-slot builder, search, element filtering and duplicate prevention.
- Four radio modes with auditable illustrative ranking logic.
- Inventory, data coverage and local settings screens.
- Windows launcher, project instructions, backend tests and browser checks.

## Milestone 2 — implemented
- Pinned genshin-db distribution and GOOD identifiers; coverage audit exposes mismatches.
- GOOD versions 1/2/3 core import; strict validation, preserved unknown records/extensions and quarantined invalid records.
- Levels through 100, ascension consistency and preserved exported talent values without adding constellation bonuses.
- Characters, weapons and artifacts linked through locations; Traveler variants share equipment and cannot occupy multiple team slots.
- 10 MiB streaming limit, JSON/record/depth limits, cross-site write protection and SQLite snapshots.
- Recognised/unknown/quarantined summaries, source version, import timestamp, inventory categories and source-description explorer.

## Milestone 3 — complete with explicit partial coverage
- Typed capabilities, abilities, damage components, elemental streams and per-record provenance for 14 characters.
- Baseline stats from actual investment; selected equipment effects and constellation upgrades.
- Active/party/caster/recipient scopes, scaling eligibility, snapshot capture and nonstacking effects.
- Four deterministic evaluators: partial direct damage delta, potential defense, application compatibility and overall heuristic fit.
- Ranked owned candidates, unranked unknowns, source links, recipient tables, action audit and confidence labels.
- Synthetic regression suite and live browser verification; account imports preserved.

## Milestone 4 — complete with bounded researched models
- Expanded to 18 partial profiles: Yelan, Kuki Shinobu, Beidou and Kokomi added.
- Existing Zhongli/Nahida/Neuvillette passives and Noelle burst/C6 conversion; selected new-profile constellations and trigger restrictions.
- Explicit fixed HP, confirmed reaction/CRIT stacks, counter charge and conditional equipment controls.
- Selected HP/ATK weapon passives, party-dependent artifact stats, timed support effects and reaction-bonus references.
- ICD streams, directional gauge costs, aura tax and isolated per-event reaction formulas with explicit ownership limits.
- Improved shields/healing and additive mitigation overlap; independently computed synthetic reference tests.
- Energy sustainability remains unresolved: bursts start ready; this stage does not claim sustained DPS.

## Milestone 5 — complete with optional simulation limits
- Owned-candidate shortlists, side-by-side quantities, differences and explicit unknowns.
- Driver/coverage mismatch warnings and controlled driver selection.
- Local named scenarios and conservative/low-HP/full-counter presets; current builds recalculated on load.
- Minimal comparison JSON download, guarded limited-mapping gcsim draft export.
- Optional user-installed CLI process adapter; private output, version provenance and bounded execution.
- No simulator is installed or executed here; draft/engine compatibility and real simulation results remain unverified.

## Milestone 6 — complete with explicit provider limits
- Grounded deterministic candidate follow-ups for buffs, defense, reactions, constellation coverage, missing data and comparisons.
- Optional Ollama/OpenAI adapters, disabled by default; minimized reviewed evidence, per-reply cloud consent and safe fallback.
- Numeric guard and plain-text rendering; AI semantic accuracy remains unverified and models cannot change rankings.
- Bounded revision-keyed caches, party-only stat copies, 24-result pagination/filtering and lazy detail rendering.
- Focus return, skip link, status announcements, reduced-motion support and responsive dialogs.
- Offline bundle integrity checks, public-data dry runs, reviewed activation and correct unused/canonical collision handling.
- Stability tests and browser checks; no live model service/API call or simulator execution performed.

## Ongoing refinement
- Expand researched profiles beyond the current 18 and close numeric/trigger gaps.
- Configure and validate optional models/simulations when the user chooses them.
- Firefox/screen-reader testing, broader performance checks and complete aura/health/energy models remain future work.

## Coverage and limits
The pinned basic catalog contains 129 character/Traveler entries, 252 weapons and 63 artifact sets, with visible identifier mismatches. This is a source snapshot, not independent current-release verification. Phase 4 numeric mechanics cover 18 partial profiles; omitted effects and reactions can change order. Unknown builds stay unknown. No exhaustive optimizer, game-process access, hosted account service or artwork bundle is included.

## Authorized audit completion — in progress
- Verified: two additional partial support profiles (20 total), explicit Fanfare/Jean conditions, core healing-buff credit, configurable scoring and strict AI-selected server statements.
- Verified: official gcsim v2.48.8 synthetic export execution, comfortable swap template correction, one independent damage event and external-result inspection.
- Fixed: Astral Mark/empty substat metadata incorrectly preventing numeric builds and simulation export.
- Still open: remaining researched roster/equipment, full aura/energy/health/new reaction models, current release completeness, broader simulation templates/mappings and environment-dependent acceptance checks. See docs/requirements-audit.md. Do not mark the entire project complete.

## Broad Section 4/5/6/8 pass — implemented increments, scope still open
- Roster-wide structured source capabilities and generic source-identified constellation talent upgrades.
- Verified pinned external identities: 118 characters, 244 weapons, 55 sets at level 100. Broad build-only exports remain distinct from reviewed rotations/default reference profiles.
- Actual simulation trigger attribution/aura uptime/energy/field time inspection and extended numeric reaction references.
- Registry/license/numeric provenance and ten-bundle offline checks; updater dry run preserves explicit source gaps.
- Remaining: full executable reference kits/equipment, automatic mixed-aura/health/energy/new-system modeling, unmapped entities and current-release proof.

Confidence refinement: goal-specific confidence and visible reasons implemented; independent reaction application models no longer inherit unrelated unknown-normal-driver penalties. Complete equipped baselines still do not imply complete combat mechanics. Sections 4/5/6/8 remain partial as audited.

Roster-wide formula-bank step: 127 combat identities now have executable conditional per-hit/stat formulas with equipped-build input and local UI. Source fixture references are explicit. Formula-bank coverage does not close Section 4 temporal mechanics or the full-roster default-ranking acceptance requirement. Next required work: researched action/timing/application profiles, temporal buff snapshots, automatic resource/health/energy flows, verified newer reaction ownership and independent cross-validation across the roster.

Lunar/Stellar increment: user-supplied KQM equation images are implemented as explicit per-event references and confirmed Polestar recording windows. Automatic special-reaction enablers, kit modifier bindings, aura ownership, automatic Vortex ownership/VD lifecycle and full rotations remain acceptance gaps; a formula calculator alone does not close Sections 4/5/6/8.

Stellar Vortex confirmed-event reference: one local area starts empty; a multi-target creation attack creates only level 1. Two later reactions grow it to level 2 without extending the three-second timer; five later reactions detonate it early without increasing the level-2 damage coefficient. Explosions apply 1U Cryo and open a five-second high-jump opportunity; consumption is not inferred. Simultaneous reset/detonation/creation ordering remains unknown when the sources do not settle it. The UI derives an explicit current/last-explosion level for the isolated formula; it does not infer enablers or contributors.

2026-10-13: ranking root causes corrected via sourced composition screening and driver recognition; 24 partial reference profiles now include selected Skirk/Escoffier/Citlali/Vodyanitsa support terms. A supplied-event, per-target aura/ICD ledger is implemented for reviewed simple interactions. Full Sections 5/6 completion still requires coexistence/resource models, character-generated timings and independent equipment/rotation validation. See docs/sections-5-6-acceptance.md; do not substitute a successful counterexample regression for full-system certification.


2026-10-13 acceptance update: extraction agreement and comprehensive evaluation matrices are separate from combat certification. Reference ranking now uses party-wide finite-charge consumption, chronological hits, delayed activation and correct cast-time snapshot capture. Unknown simultaneous consumption remains visible. Do not close full-roster/all-equipment acceptance from these checks; see the completed/outstanding checklist in docs/requirements-audit.md.

Final 2026-10-13 validation evidence: 22,223 synthetic formula evaluations passed, covering 127 combat identities/C0–C6/coupled talent levels 1–10 and all individual source conditions at talent 9, 253 weapons/R1–R5 and conditions, 63 sets/1–4-piece thresholds and conditions. 262 pytest tests and eight ranking scenario checks passed. These are evaluation/regression checks, not all-effects independent certification. Runtime v0.10.2.


2026-10-13: Energy accounting acceptance increment: supplied confirmed events now resolve standard pickups, flat energy, cooldown/readiness and selected actual-equipment activation. Full character-generated timelines, every-kit energy/resource binding and ranking integration remain open. Do not close comprehensive milestones from the isolated energy trace.


2026-10-13 full-kit acceptance check: all 127 combat identities have explicit named-talent/passive, attack, C1–C6 and rotation acceptance requirements. No full-kit approvals exist (0/127). Hashed implementation/tests/oracles, reviewed sources and a game version are required; finite-only or changed/private evidence cannot certify completion. This safeguard is not new combat-kit implementation. Report docs/character-kit-coverage.json; pinned manifest data/mechanics/kit-validation.json. 299 pytest tests and sixteen bundle checks pass. Runtime v0.10.4. Full-kit/rotation implementation remains outstanding.


### 2026-10-16 — Xiangling event adapter
Implemented a shared bounded clock plus Xiangling generated E/Q and supplied attack/contact/resource events, delayed snapshots, ICD/aura consumption and C1–C6 behavior. Actual-build and explicitly synthetic traces have an API and interactive editor. Ranking references now use separate sourced hit schedules and snapshot times. 345 tests and 17 bundle integrity checks pass. Full-party automatic timelines, Guoba Swirl, unsupported reaction lifecycles, equipment trigger coverage and browser acceptance remain open; no full-kit approval is inferred.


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
