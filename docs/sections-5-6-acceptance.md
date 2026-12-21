# Sections 5 and 6 acceptance — 2026-10-13

Both sections remain **partial**. The counterexamples are regression cases, not proof of whole-game correctness.

| Requirement | Current evidence | Remaining acceptance work |
|---|---|---|
| ICD and application opportunities | Profile ICD filters and per-target supplied-event tests | Verified generated hit schedules for every character/ability/constellation; shared/special ICD groups |
| Aura tax, decay and refresh | Chronological supplied-event gauge ledger, original non-Pyro decay and Pyro refresh exception tests | All coexistence/secondary-aura systems, innate auras, enemy shields, geometry and true same-frame priority |
| Directional consumption and ownership | Vape/Melt/Bloom/Overload/Superconduct/Swirl/Crystallize tests; creator vs direct Lunar damage separated | Freeze, EC, Burning, Quicken and all newer field/core/resource ownership and damage lifecycles |
| Multi-target behavior | Independent explicit target aura/ICD state | Position-dependent Swirl spread, hitboxes, target selection and simultaneous enemy interactions |
| Lunar/Stellar formulas | All five isolated formula types, confirmed Polestar/Vortex state helpers | Automatic enablers, kit bindings, Verdant Dew, Moondrift/cloud/Vortex contributor dynamics and resource consumption |
| Actual equipped builds | Read-only GOOD linking, ambiguity blocks, levels/refinements/artifact stat lines | Full independent validation across all equipment/characters, including conditional stats and mixed-scaling interactions |
| Full item formula source coverage | 253 weapon/63 artifact conditional sheets and finite probes in separate calculator | Source coverage is not independent correctness; each passive/set requires external numeric/scope/timing verification |
| Recommendation item integration | Reviewed item subset plus Citlali signature/Scroll, Skirk Azurelight/Finale and Escoffier Symphonist terms | All item effects integrated with a chronological action/health/energy/stack ledger; Sweet Echoes and other unresolved terms |
| Automatic activation and uptime | Explicit bounded reference conditions; no automatic maximum stacks | Rotation-derived activation/expiry/refresh, shared proc consumption, snapshot capture and finite-resource feasibility |
| Reported team failures | Synthetic all-mode cases; live preserved-account checks; composition/field groups precede partial scores | Full comparable rotations and total-team DPS. Nefer/Lauma/Columbina damage is still omitted from reference ranking; Skirk burst-only damage is unknown |

Composition screening is an explainable safety against comparing misleading partial totals. It does not prove that every screened tradeoff is weaker in a fully optimized rotation. Explicit split/burst-only plans and compensating buffs can change results.

No real account was used as a synthetic fixture or saved in this report. The generated verification JSON contains synthetic data only.


2026-10-13 increment: supplied reference hits now share finite caster/effect budgets across actors and consume them chronologically. Unknown same-frame competition is excluded/reported. Delayed activation, expiry and cast-time snapshot capture have independent numeric regressions. This closes per-character budget duplication and component-order consumption defects; it does not close automatic resource generation/refresh, all-item lifecycle bindings or independently verified full rotations. Numeric extraction comparison agrees on 51,511 values; this is not all-equipment passive certification.


2026-10-13: Energy increment: standard supplied-event accounting and selected actual-equipment bindings are implemented with 3,490 independent oracles and 33 focused tests. Source timing/overwrite gaps exposed during validation are handled explicitly. Full automatic all-character application/energy/health/resource schedules and independent all-equipment correctness remain outstanding.
