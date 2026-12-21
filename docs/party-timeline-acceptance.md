# Shared party timeline acceptance — 2026-10-16

Status: partial. This increment does not complete the requested automatic shared timeline, full kits or recommendation integration for these nine characters. Full-kit acceptance remains 0/127. In particular, neither passing tests nor a runnable per-hit binding establishes full temporal combat correctness.

Implemented and checked:
- One shared clock, target/ICD ledger, independent-expiry finite pools, actual-build read-only API and an explicit synthetic-build path for Nefer, Lauma, Columbina, Nahida, Mualani, Mavuika, Sandrone, Odette and Yae Miko. No account changes or external account transmission.
- Source-bound ordinary and independent special-damage pipelines; ordinary DMG% and DEF are excluded from Lunar/Stellar direct hits. Known missing application data invalidates downstream aura certainty. Cross-actor simultaneous elemental applications remain unresolved.
- Nefer: two skill charges, Shadow Dance/performance gates, Veils and C2 EM windows, C1 scaling including C6 converted hits, C4 Dendro reduction/linger, C6 second-hit replacement and a separately gated post-performance extra contact.
- Lauma: hold consumes shared Dew, Moon Song conversion is once per burst, independent Pale Hymn expiry and per-target spending, A1/A4, C1 potential healing, C2 enhancements, C4 refund, C6 eight-trigger budget, 16-frame delayed extra hit, stack generation and normal replacement. C6 normal conversion and its subsequent hit buff spend separate charges. Multi-target C6 stack-generation ambiguity remains explicit.
- Columbina: HP-bound skill/burst/cleanse/interference contacts, three-contact cleanse budget, separate Moonridge Dew and regular-Dew-first consumption, conditional Lunacy/C2/C4/C6 effects. Gravity activation is observed input; continuous accumulation is not implemented.
- Nahida: post-hit marking, dynamic Tri-Karma reference, party-element/C1 burst effects, active-only nonrecursive EM sharing, C4 marked-count EM and bounded C6 normal/charged triggers.
- Mualani: surfing/Nightsoul state, collision cooldown and Momentum, HP-based bite and first-use/C6 enhancement, separate Puffer generation/pickup, C4 energy/burst enhancement, A4 stack consumption. Missile geometry and C2 refund timing remain open.
- Mavuika: shared Fighting Spirit from modeled Nightsoul use/normal hits, minimum burst gate and consumption, burst-dependent coefficients, live/decaying versus C4 support bonus, C1/C2 states and gated C6 contact allowances.
- Sandrone/Odette: confirmed Radiance with Conduct priority, source-bound direct Stellar hits, observed Decoding/repair and Refined Tactics, C4/C6 contact allowances, summon/duet gates, independent Splendor transfer ticks, C1 extra damage and C2 resistance scopes. Automatic heat and attack schedules remain open.
- Yae Miko: three charge/recharge slots, confirmed adjacency-dependent dynamic Sakura levels, burst summon destruction, A1 charge restoration, C1 per-bolt refund (once per bolt, not per target), A4/C4 and C6 DEF ignore.
- Browser editor under Data & Mechanics: choose up to four of the nine characters, enter casts/contacts/resource observations, view resource logs and conditional per-hit results. Synthetic Lunar-Bloom example, real owned-build path, party-limit guard, event removal and Sandrone Stellar pipeline exercised in the in-app browser.

Validation:
- 407 pytest cases pass, including 62 new party-timeline cases; selected literal numerical and behavioral oracles plus C0/C6 source-parameter presence checks. The parameter presence matrix is not independent semantic validation of every talent/constellation.
- 18 pinned bundles pass integrity checks; eight existing recommendation scenarios pass; frontend modules pass syntax checks.
- Browser synthetic example: shared Lunar-Bloom/Dew-to-performance flow executes; complete total correctly remains unavailable for unresolved Nefer application and Columbina Gravity bindings. A supplied Sandrone beam uses the Stellar-Conduct pipeline and keeps unverified application explicit. No active-account values are stored in this report.

Shared work still outstanding:
- Automatic complete cast/hit schedules, animation locks/cancels, snapshot distinctions, target geometry/propagation and hitlag for every requested kit.
- Full coexistence/reaction ownership including Quicken/Freeze/EC/Burning and Lunar/Stellar enablers/fields; HP/survival and all-equipment activation/consumption lifecycles.
- Fully verified continuous Verdant Dew, Gravity, Decoding and other resource generation. The current primary references disagree on exact Dew refill constants; observed events are not automatic verified activation.
- Independent acceptance of every ability, passive, constellation and cross-item interaction.
- Integration of complete verified rotations into default fourth-slot ranking. Current ranking is still the separate 24-profile partial model. API coverage explicitly reports that these supplied-contact adapters do not affect default scores. No unsupported aggregate is promoted to ranking evidence.

Character-specific remaining work:

Nefer:
- Verified gauge/ICD, hitmarks, cancels and snapshot distinctions for all attacks.
- Continuous Slither/A4/C4 Verdant Dew acceleration, seed conversion/absorption geometry and saturated Veil refresh ordering.
- Fully scheduled C6 completion and sustained rotations.

Lauma:
- Automatic Sanctuary casts/hit scheduling, skill particles, geometry, healing effectiveness and every equipment interaction.
- Complete Nascent-Gleam reaction critical behavior and ordinary Bloom/Hyperbloom/Burgeon lifecycle bindings.

Columbina:
- Automatic continuous Gravity attribution, dominance/ties, interference hit scheduling and stochastic domain effects.
- Independently settled continuous Verdant/Moonridge Dew timing and all elemental C2/C6 branches.

Nahida:
- Complete coexistence, Quicken/Aggravate/Spread and C2 DEF-shred/reaction critical lifecycles.
- Full animation schedules, marked-target geometry, particle generation and automatic equipment triggers.

Mualani:
- Automatic surfing/contact/missile geometry, particle generation and exact C2 additional Nightsoul tick scheduling.
- Full motion/Phlogiston/Nightsoul Transmission branches and sustained rotations.

Mavuika:
- Complete animation/form transitions, particle generation and automatically scheduled C6 attacks.
- Hitlag-sensitive Nightsoul/Fighting Spirit timelines, Phlogiston branches and full item uptime.

Sandrone:
- Verified continuous Decoding gain/decay/repair rates, beam cadence and all gauge/ICD bindings.
- Automatically scheduled C4/C6 hits, independent C2/C6 category interactions and full rotations.

Odette:
- Full summon/duet contact schedules, particles and application streams.
- Complete upgraded-double special hits, C4 scheduling and cross-system/target interactions.

YaeMiko:
- Automatic placement geometry, turret cadence/particles and animation locking.
- Current Witch/Revelation/Stellar variant reconciliation and every item/passive interaction.

Research/provenance:
- Character kit descriptions and selected mechanics: the KQM character pages linked in data/mechanics/party-timeline.json. Several entries explicitly state that timing findings have not yet been added; numeric metadata does not fill those gaps.
- Existing pinned genshin-db parameters and GO formula source review; excluded ordinary-pipeline special sheets remain excluded. New direct bindings use the separate KQM Lunar/Stellar calculator.
- Official gcsim reference inspected at commit 4eda9fc5f818d7a742f2a967f38fbbde6db84303. No AGPL implementation code was incorporated, no simulator is called over HTTP, and no CLI was installed/invoked. Facts checked include Lauma C6's 16-frame delay/zero application and attack replacement, Columbina burst 2U/no ICD, Mavuika skill/ring/burst application and Mualani burst application.
- Dew discrepancy: current gcsim uses 146-frame partial refill and a 149-frame activity window; KQM describes nominal 2.5-second progress. Overlap, accelerated refill and exact frame ordering remain uncertified. No current game version is invented.
