# Genshin Team Lab testing record

**419 automated tests passed.** The suite uses synthetic rosters and
temporary account databases. It verifies application behaviour against
documented expectations. Combat estimates still depend on model coverage
and the assumptions in [the recommendation guide](RECOMMENDATION_LOGIC.md).

## Evidence

| Check | Environment | Result |
|---|---|---|
| [GitHub Actions run 51055163254](https://github.com/Camel360/genshin-analyser/actions/runs/51055163254) | 22 December 2026, commit `f014c56`, Python 3.12 | Ubuntu and Windows regression jobs passed. The security job passed. |
| Local pytest rerun | Linux, Python 3.12, same commit | 419 passed, 1 test-client deprecation warning |
| [Bundle verification](tools/check_game_data.py) | Offline, committed data | Passed the digest and coverage checks, including reaction tables and party timeline data. |
| [Synthetic party scenarios](tools/verify_party_scenarios.py) | Python optimisation enabled | All eight team and mode combinations passed the ordering and driver checks. |

## What the tests establish

| Risk | Control and evidence |
|---|---|
| Account corruption | [Import tests](tests/test_import.py) check that invalid imports preserve the active account. [Test isolation](tests/conftest.py) redirects account storage to a temporary database. |
| Unintended cloud processing | [Provider tests](tests/test_phase6.py) require consent for each cloud reply, inspect the simulated request and check fallback behaviour. |
| Altered source data | [Vendor tests](tests/test_vendor_integrity.py) reject changed cached inputs. The offline verifier checks raw file digests against the reviewed manifests. |
| Unsafe external access | [Boundary tests](tests/test_tool_boundaries.py) cover host and scheme restrictions, redirects, response limits, local service identity and simulator argument and environment handling. |
| Misleading results | [Simulation tests](tests/test_simulation_results.py) check that external results stay separate from account data and recommendation rankings. |

## Repeat the checks

Activate a fresh Python 3.12 virtual environment in the repository root.
No player export, provider key or simulator installation is required.

```sh
python -m pip install -r requirements-lock.txt
python -m pip check
python tools/check_game_data.py
python -m pytest -q
python -O -c "from tools.verify_party_scenarios import verify; print(len(verify()['cases']))"
```

Expect an OK bundle result and eight scenarios. Investigate digest failures
against [source provenance](DATA_SOURCES.md) before changing any approved hash.

## Manual acceptance checklist

These steps are available for the next interactive review. No separate
maintainer acceptance result is recorded here.

1. Start the application using the [README](README.md) and select the demo roster.
2. Choose three characters and compare the recommendations in all four modes.
3. Inspect the explanation and coverage limitations for one candidate.
4. In an isolated test profile, import the [synthetic GOOD fixture](tests/fixtures/synthetic-good-v3.json). Check that a rejected import leaves the active roster intact.

Report only the revision, platform, outcome and sanitised observations.
Keep account files, identifiers, provider credentials and prompts private.

## Security and limitations

The [workflow](.github/workflows/security.yml) scans tracked files against a
reviewed secret baseline, audits pinned dependencies, runs Bandit at every
severity and generates a CycloneDX inventory. Two documented exceptions
cover the simulator subprocess import and invocation. See the
[risk register](SECURITY.md) for the rationale and review procedure.

Provider and simulator boundary tests use test doubles. This run provides
no evidence of live cloud availability, native simulator compatibility or
macOS operation. File integrity checks cannot establish redistribution rights
or confirm that the bundled mechanics match the latest game release.
