# StackStorm-3 (`stackstorm-3`) Project Guide

## Purpose & Strategy
The **`stackstorm-3`** GitHub organization maintains an upstream-ahead fork of StackStorm (`StackStorm/*`) so fixes, performance improvements, and releases can be shipped quickly via GitHub Actions (including Rocky Linux 10 / `el10` RPMs) without needing a local on-site build environment.

- **Upstream-ahead model**: Always **merge** (never force-reset) upstream `StackStorm/*` commits into `stackstorm-3/*` so `stackstorm-3` stays current with upstream improvements while preserving local patches, `stackstorm-3/*` dependency URLs, and version stamps.
- **No CircleCI**: CircleCI has been removed from `stackstorm-3/st2` (`.circleci/` and `.circle/` deleted) and replaced with GitHub Actions (`.github/workflows/build-packages.yaml`).

---

## GitHub Organization & Repositories (`https://github.com/stackstorm-3`)

| Repository | Upstream Source | Notes |
|---|---|---|
| `stackstorm-3/st2` | `StackStorm/st2` | Main repo. Includes merged fixes, GHA package build, and `3.10dev+st3` version stamp. |
| `stackstorm-3/orquesta` | `StackStorm/orquesta` | Workflow engine library; `st2` pulls `git+https://github.com/stackstorm-3/orquesta.git`. |
| `stackstorm-3/st2-auth-ldap` | `StackStorm/st2-auth-ldap` | LDAP auth backend; `st2` pulls from `stackstorm-3`. |
| `stackstorm-3/st2-auth-backend-pam` | `StackStorm/st2-auth-backend-pam` | PAM auth backend; `st2` and `st2-packages` pull from `stackstorm-3`. |
| `stackstorm-3/st2-auth-backend-flat-file` | `StackStorm/st2-auth-backend-flat-file` | Flat-file auth backend. |
| `stackstorm-3/st2-rbac-backend` | `StackStorm/st2-rbac-backend` | RBAC backend; `st2` pulls from `stackstorm-3`. |
| `stackstorm-3/st2-packages` | `StackStorm/st2-packages` | RPM/DEB spec & Docker Compose build/test harness used by `.github/workflows/build-packages.yaml`. |
| `stackstorm-3/st2packaging-dockerfiles` | `StackStorm/st2packaging-dockerfiles` | Dockerfiles for `packagingbuild`, `packagingtest`, and `packagingrunner` images. |
| `stackstorm-3/st2-dockerfiles` | `StackStorm/st2-dockerfiles` | One-service-per-container Dockerfiles used by K8s & Docker Compose. |
| `stackstorm-3/st2packs-dockerfiles` | `StackStorm/st2packs-dockerfiles` | Dockerfiles for `st2packs-builder` and `st2packs-runner`. |
| `stackstorm-3/stackstorm-k8s` | `StackStorm/stackstorm-k8s` | Kubernetes Helm chart (formerly `stackstorm-ha`); includes merged `StackStorm/stackstorm-k8s#440` (`deps_fix`). |
| `stackstorm-3/st2web` | `StackStorm/st2web` | StackStorm Web UI. |
| `stackstorm-3/st2-docker` | `StackStorm/st2-docker` | Docker Compose deployment repo. |
| `stackstorm-3/agents` | *(original)* | Publishes this `AGENTS.md` project guide for future agents. |

---

## Upstream PRs / Customizations Currently in `stackstorm-3/st2:master`
Merged onto `StackStorm/st2:master`:
- **#6353**: `with: items` persistent storage (`TaskItemStateDB`) and speed improvements
- **#6399**: Inquiry race condition fix, `default_with_items_concurrency`, bounded DB retry `stop_max_delay`
- **#6400**: Bulk query for canceled tasks
- **#6402**: Bootstrap resume workflows config options (`bootstrap_enabled`, `bootstrap_lookback_days`, `st2-bootstrap-workflow`)
- **#6403**: Optional unrooting of `st2actionrunner` and `st2workflowengine` + `[system_security]` (`st2-setup-sudo`)
- **#6404**: Sensor state tracking (`SensorInstanceDB`), respawn config, `process_abandoned` trigger
- **#6425**: Queue consumer `prefetch_count=1` & `concurrency` options for workflow engine, rulesengine, notifier, scheduler

Fork-specific adjustments in `stackstorm-3/st2:master`:
- `.github/workflows/build-packages.yaml`: GitHub Actions RPM/DEB build & test workflow (migrated from CircleCI).
- `.circleci/` and `.circle/` removed.
- `st2client/tests/unit/test_formatters.py`: Normalizes `wcwidth` path-wrapping difference on `"/opt/stackstorm/packs/sensu"` so both Pants (`wcwidth 0.9.2`) and Makefile `CI` (`wcwidth 0.9.6+`) pass.
- `scripts/ci/submit-codecov-coverage.sh`: Skips Codecov upload cleanly when `CODECOV_TOKEN` secret is unset.
- Internal dependencies (`orquesta`, `st2-auth-ldap`, `st2-auth-backend-pam`, `st2-rbac-backend`) pointed to `stackstorm-3/*` across `requirements*.txt`, `st2*/requirements*.txt`, `contrib/runners/orquesta_runner/*requirements*.txt`, and `lockfiles/st2.lock`.

---

## Versioning Convention (`+st3`)
To clearly distinguish `stackstorm-3` builds from upstream StackStorm releases while staying compliant with PEP 440, SemVer 2.0 (`st2common/st2common/util/versioning.py`), and `rpmbuild`:
- **`master` (development builds)**: `__version__ = "3.10dev+st3"` across all 18 component/runner `__init__.py` files (`st2common`, `st2client`, `st2api`, `st2actions`, `st2auth`, `st2reactor`, `st2stream`, `st2tests`, and all 10 `contrib/runners/*`), and default `pkg_release: "1.st3"` in `.github/workflows/build-packages.yaml`.
  - Produces RPMs named `st2-3.10dev+st3-1.st3.el10.x86_64.rpm`, `st2 --version` showing `3.10dev+st3`, and `GET /v1/` reporting `"version": "3.10dev+st3"`.
- **Tagged real releases**: On a release branch/tag (e.g. `v3.10.0+st3`), drop `dev` and set `__version__` across the 18 `__init__.py` files to the release version (e.g. `"3.10.0+st3"`). Pushing a `v*.*.*` tag automatically triggers `Build Packages` and publishes the RPM to GitHub Releases.
- **Never use `-st3` in `__version__`**: RPM `Version:` forbids `-`, and SemVer treats `-st3` as a pre-release lower than `3.10.0`. Always use `+st3`.

---

## RPM Build & CI Workflows (`stackstorm-3/st2`)
- **Build Packages (`.github/workflows/build-packages.yaml`)**:
  - Runs on `ubuntu-24.04` using Docker & Docker Compose v2.
  - Checks out `stackstorm-3/st2` and clones `stackstorm-3/st2-packages` (`master` by default), patches `PIP_VERSION` from `st2/Makefile`, populates `st2-packages-vol` (with `chown -R 0:0`), and runs `.circle/docker-compose.sh pull/build/test <distro>`.
  - Trigger manually via **Actions → Build Packages → Run workflow** (`distro`: `el10` default, or `el9`, `jammy`, `noble`; `run_tests`: `true`; `pkg_release`: `1.st3`) or automatically on `v*.*.*` tags.
  - Artifacts are uploaded as `st2-packages-<distro>` (retained 30 days) and attached to GitHub Releases on `v*.*.*` tags.
- **CI / Test / Lint workflows**:
  - `Test` (`.github/workflows/test.yaml`): Pants unit, pack, integration, cluster, and self-check tests across Python 3.10–3.12 (uses `lockfiles/st2.lock`).
  - `Lint` (`.github/workflows/lint.yaml`): `black`, `flake8`, `pylint`, `bandit`, `shellcheck`, `shfmt`, OpenAPI/schemas, and `st2-config-gen`.
  - `CI` (`.github/workflows/ci.yaml`) & `Orquesta CI` (`.github/workflows/orquesta-integration-tests.yaml`): Legacy Makefile test suites.
- **Automated Upstream Sync (`stackstorm-3/agents/.github/workflows/upstream-sync.yaml`)**:
  - Runs daily at `06:00 UTC` (or manually via `workflow_dispatch` with `auto_merge` toggle and optional `repo` filter) using `scripts/upstream_sync.py`.
  - Requires repository Actions secret `STACKSTORM3_SYNC_TOKEN` (classic GitHub PAT with `repo` + `workflow` scopes).
  - Unmodified mirrors fast-forward directly via GitHub's `merge-upstream` API; customized forks (`st2`, `st2-packages`, `stackstorm-k8s`) merge `StackStorm/<repo>:master` into `sync/upstream-master`, open a PR, auto-merge when required checks pass (if `auto_merge` is `true`), or open/update a GitHub Issue on merge conflicts.

---

## Maintainer Checklist for Future Agents
1. **Syncing from upstream `StackStorm/*`**:
   - Merge upstream changes into `stackstorm-3/*` (never overwrite `master`).
   - Preserve `stackstorm-3/*` git URLs in `requirements.txt`, `requirements-pants.txt`, `st2auth/*requirements*.txt`, `st2common/*requirements*.txt`, `contrib/runners/orquesta_runner/*requirements*.txt`, `lockfiles/st2.lock`, and `st2-packages/packages/st2/in-requirements.txt`.
   - Preserve `3.10dev+st3` (or current `+st3` version) across all 18 `__init__.py` files, `.github/workflows/build-packages.yaml`, the `test_formatters.py` `wcwidth` normalization, and the `submit-codecov-coverage.sh` guard.
2. **Config changes**: `Lint` (`st2-config-gen`) enforces **alphabetical order** of options inside every `[section]` of `conf/st2.conf.sample`.
3. **Lockfiles**: Any change to `requirements-pants.txt` must keep `lockfiles/st2.lock` in sync (`generated_with_requirements` and artifact entries).
4. **Public repo hygiene (CRITICAL)**: All `stackstorm-3` repositories (including `stackstorm-3/agents` and this `AGENTS.md`) are **public**. Never write or commit **any** private, corporate, or local-machine information—including tokens, secrets, local filesystem paths, internal hostnames/URLs, private emails, or non-public remotes. Verify git remotes point to `https://github.com/stackstorm-3/...` before pushing.
