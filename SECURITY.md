# Security and risk register

Team Lab assumes a trusted single-user computer. Keep the listener on
127.0.0.1. Anyone with local access to the service or account files can
potentially read personal information. SQLite stores account data in plaintext.

| Risk | Implemented control and evidence | Remaining action |
|---|---|---|
| Untrusted account import | Size and schema checks, atomic replacement, isolated test databases. See tests/test_import.py. | Use synthetic fixtures for demonstrations. |
| Unintended cloud disclosure | Deterministic default, configuration gate, per-reply consent and fixed endpoints. See tests/test_phase6.py. | Inspect questions and previews before sending. |
| Stale or altered data | Raw SHA-256 checks and reviewed vendor file list. See tools/check_game_data.py and tests/test_vendor_integrity.py. | Review upstream changes before repinning. |
| Model error | Partial coverage and explicit assumptions in RECOMMENDATION_LOGIC.md | Validate important decisions independently. |
| Redistribution | Upstream notices and source inventory in DATA_SOURCES.md | Resolve rights for game text and derived data before publication. |

## Data lifecycle

Imports preserve source fields and keep the latest five account snapshots
in data/accounts/accounts.sqlite3. Switching to the demo leaves snapshots
on disk. To remove them, stop Team Lab, review backups and remove the database
and its sidecars. Review data/accounts/simulations/, browser site storage,
downloads and the original GOOD files separately. File deletion cannot
guarantee erasure from backups or synchronized storage.

Optional Ollama requests go to a local service. OpenAI receives the question
and selected evidence choices when enabled and approved. The adapter requests
store=false. Provider policies still apply. Avoid entering identifiers or
credentials in questions. Disable cloud access by removing TEAMLAB_ALLOW_CLOUD
and TEAMLAB_OPENAI_API_KEY from the launch environment and restarting.

## Reporting and verification

Use GitHub's private vulnerability reporting if enabled, or a private channel
agreed with the maintainer. If neither is available, request a private channel
without posting details. Include the affected revision, impact and a synthetic
reproduction. Never post credentials or real account files.

Install requirements-security.txt in a separate Python 3.12 environment.
Run the following there from the project root.

```sh
pre-commit install
pre-commit run --all-files
pip-audit --disable-pip --no-deps -r requirements-lock.txt
bandit -r -x ./tests,./.venv,./.venv-security .
cyclonedx-py requirements requirements-lock.txt --output-reproducible --of JSON -o sbom.json
```

The local hook checks staged files. CI checks the tracked snapshot, audits
pinned Python packages, blocks new Bandit findings at all severities and runs Linux
and Windows tests. Review lower-severity findings separately. Review every
new fingerprint before accepting a baseline change. Never regenerate the
baseline just to pass a check. Rescan history before public release.

The CycloneDX inventory covers the application and test lockfile. It excludes
operating system packages, CI tooling and separately bundled assets. Regenerate
it when dependencies change. Dependabot proposes weekly updates. Review pins,
transitive dependencies and regression results together.

## Static analysis review

The launcher probes a fixed loopback address directly. Public data tools
accept only HTTPS on api.github.com, raw.githubusercontent.com or pypi.org,
reject redirects and limit response sizes. Verification scripts use explicit
errors so checks remain active under Python optimization.

Bandit has two line-specific exceptions in tools/run_gcsim.py for the
subprocess import (B404) and invocation (B603). The adapter resolves the
executable, checks its name, builds fixed argument lists, disables shell
execution, limits environment variables and enforces a timeout. Only use a
trusted installation. A filename cannot authenticate an executable. Review
these exceptions with `bandit --ignore-nosec -r tools` when changing the adapter.
See [third-party inventory](THIRD_PARTY.md) for dependency scope.
