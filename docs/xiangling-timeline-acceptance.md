# Xiangling timeline acceptance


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
