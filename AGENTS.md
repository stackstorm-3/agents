# StackStorm-3 (`stackstorm-3`) Project Guide

## Purpose & Strategy
The **`stackstorm-3`** GitHub organization maintains an upstream-ahead fork of StackStorm (`StackStorm/*`) so fixes, performance improvements, and releases can be shipped quickly via GitHub Actions (including Rocky Linux 10 / `el10` RPMs) without needing a local on-site build environment.

- **Upstream-ahead model**: Always **merge** (never force-reset) upstream `StackStorm/*` commits into `stackstorm-3/*` so `stackstorm-3` stays current with upstream improvements while preserving local patches, `stackstorm-3/*` dependency URLs, and version stamps.
- **No CircleCI**: CircleCI (`.circleci/`) has been removed from all migrated `stackstorm-3` repos (`st2`, `st2-packages`, `st2web`, `st2-dockerfiles`, `stackstorm-k8s`, `st2docs`; note `st2-packages` retains `.circle/` helper scripts used by `st2`'s `Build Packages` workflow) and replaced with GitHub Actions.

---

## GitHub Organization & Repositories (`https://github.com/stackstorm-3`)

| Repository | Upstream Source | Notes |
|---|---|---|
| `stackstorm-3/st2` | `StackStorm/st2` | Main repo. Includes merged fixes, GHA package build, and `3.10dev+st3` version stamp. |
| `stackstorm-3/orquesta` | `StackStorm/orquesta` | Workflow engine library; `st2` pulls `git+https://github.com/stackstorm-3/orquesta.git`. |
| `stackstorm-3/st2-auth-ldap` | `StackStorm/st2-auth-ldap` | LDAP auth backend; `st2` pulls from `stackstorm-3`. |
| `stackstorm-3/st2-auth-backend-pam` | `StackStorm/st2-auth-backend-pam` | PAM auth backend; `st2` and `st2-packages` pull from `stackstorm-3`. |
| `stackstorm-3/st2-auth-backend-flat-file` | `StackStorm/st2-auth-backend-flat-file` | Flat-file auth backend. |
| `stackstorm-3/st2-rbac-backend` | `StackStorm/st2-rbac-backend` | RBAC backend; `st2` pulls from `stackstorm-3`; `Makefile` points to `stackstorm-3/st2.git` and unit tests updated for `ActionExecutionDB.liveaction_id`. |
| `stackstorm-3/st2-packages` | `StackStorm/st2-packages` | RPM/DEB spec & Docker Compose build/test harness used by `.github/workflows/build-packages.yaml`; mirrors PR `#6403` unrooting (`User=st2`, `st2-setup-sudo`) and removes unused `.circleci/config.yml` (keeping `.circle/`). |
| `stackstorm-3/st2packaging-dockerfiles` | `StackStorm/st2packaging-dockerfiles` | Dockerfiles for `packagingbuild`, `packagingtest`, and `packagingrunner` images; published to `ghcr.io/stackstorm-3/*` via `.github/workflows/docker.yaml`. |
| `stackstorm-3/st2-dockerfiles` | `StackStorm/st2-dockerfiles` | One-service-per-container Dockerfiles updated for `3.10`/`+st3`, non-PackageCloud installs, and `ghcr.io/stackstorm-3/*` (`3.10dev-st3` tag) via `.github/workflows/docker.yaml`. |
| `stackstorm-3/st2packs-dockerfiles` | `StackStorm/st2packs-dockerfiles` | Dockerfiles for `st2packs` (`builder`/`runtime`), published to `ghcr.io/stackstorm-3/st2packs` via `.github/workflows/docker.yaml`. |
| `stackstorm-3/stackstorm-k8s` | `StackStorm/stackstorm-k8s` | Kubernetes Helm chart (formerly `stackstorm-ha`); includes merged `StackStorm/stackstorm-k8s#440` (`deps_fix`), CircleCI → GHA E2E migration, and `ghcr.io/stackstorm-3/*` (`3.10dev-st3`). |
| `stackstorm-3/st2web` | `StackStorm/st2web` | StackStorm Web UI; stamped `3.10dev+st3` (`1.st3`), CircleCI removed, builds `el10`/`el9`/`jammy`/`noble` packages via `.github/workflows/build-packages.yaml`. |
| `stackstorm-3/st2-docker` | `StackStorm/st2-docker` | Docker Compose deployment repo; updated to `ghcr.io/stackstorm-3/*` (`3.10dev-st3`, `st2chatops` commented out). |
| `stackstorm-3/st2docs` | `StackStorm/st2docs` | StackStorm documentation; built with Sphinx and published to GitHub Pages via `.github/workflows/docs.yaml`. |
| `stackstorm-3/agents` | *(original)* | Publishes this `AGENTS.md` project guide for future agents. |

---

## Upstream PRs / Customizations Currently in `stackstorm-3/st2:master`
Merged onto `StackStorm/st2:master`:
- **#6353**: `with: items` persistent storage (`TaskItemStateDB`) and speed improvements
- **#6399**: Inquiry race condition fix, `default_with_items_concurrency`, bounded DB retry `stop_max_delay`
- **#6400**: Bulk query for canceled tasks
- **#6402**: Bootstrap resume workflows config options (`bootstrap_enabled`, `bootstrap_lookback_days`, `st2-bootstrap-workflow`)
- **#6403**: Optional unrooting of `st2actionrunner` and `st2workflowengine` + `[system_security]` (`st2-setup-sudo`), plus `stackstorm-3` runtime fixes (`SETENV:`, `Defaults:st2 !pam_acct_mgmt`, rule ordering in `st2-setup-sudo`, and `CacheDirectory=st2` + `HOME=/var/cache/st2` on `st2actionrunner@.service`)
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

## Version Bumping Process

### 1. Files That Store Versions Across `stackstorm-3`
- **`stackstorm-3/st2`** (must update **all 18** files—`scripts/populate-version.sh` does not overwrite files that already define `__version__`):
  - `st2common/st2common/__init__.py` (API `/v1/`, `package.meta`, `st2common`)
  - `st2client/st2client/__init__.py` (`st2 --version`, `st2client` wheel pin in `st2-packages`)
  - `st2actions/st2actions/__init__.py`, `st2api/st2api/__init__.py`, `st2auth/st2auth/__init__.py`, `st2reactor/st2reactor/__init__.py`, `st2stream/st2stream/__init__.py`, `st2tests/st2tests/__init__.py`
  - All 10 runners: `contrib/runners/*_runner/*_runner/__init__.py` (`action_chain_runner`, `announcement_runner`, `http_runner`, `inquirer_runner`, `local_runner`, `noop_runner`, `orquesta_runner`, `python_runner`, `remote_runner`, `winrm_runner`)
  - `CHANGELOG.rst` (release heading & date)
  - `.github/workflows/build-packages.yaml` (`pkg_release` default)
- **Sibling repos that track the `st2` release version**:
  - `stackstorm-3/st2-auth-ldap`: `st2auth_ldap/__init__.py` (`__version__`)
  - `stackstorm-3/st2-rbac-backend`: `st2rbac_backend/__init__.py` (`__version__`)
  - `stackstorm-3/st2web`: `package.json` (`"st2_version"`)
  - `stackstorm-3/st2-dockerfiles`: `Makefile` (`ST2_VERSION`, `DISTRO`, `DOCKER_REGISTRY`, `DOCKER_TAG`)
  - `stackstorm-3/stackstorm-k8s`: `Chart.yaml` (`appVersion`, chart `version`) and `values.yaml` (image tags)
  - `stackstorm-3/st2docs`: `version.txt` (`3.10dev` on `master`; `3.10` on `v3.10` release branch)
- **Independent versions** (bump only when their own libraries change):
  - `stackstorm-3/orquesta` (`orquesta/__init__.py`), `st2-auth-backend-pam`, `st2-auth-backend-flat-file`

### 2. Cutting a Release (e.g. `3.10.0+st3`)
1. **Freeze/release Layer 1 deps first** (if modified): bump/tag `orquesta`, `st2-auth-ldap` (`3.10.0+st3`), `st2-rbac-backend` (`3.10.0+st3`), and `st2-auth-backend-pam`. If `st2` pins specific tags/commits or transitive deps changed, update `requirements*.txt` / `st2*/in-requirements.txt` and regenerate `lockfiles/st2.lock` (`pants generate-lockfiles --resolve=st2`).
2. **Create release branch in `stackstorm-3/st2`** (e.g. `v3.10` from `master`).
3. **Bump `st2` version to `3.10.0+st3`** across all 18 `__init__.py` files (dropping `dev`), update `CHANGELOG.rst` from `in development` to `3.10.0+st3 - <Date>`, and verify `Test`, `Lint`, and `Validate Pants Metadata` pass.
4. **Tag and push `v3.10.0+st3`** (matches `v[0-9]+.[0-9]+.[0-9]+*` in `.github/workflows/build-packages.yaml`). GitHub Actions automatically builds/tests the RPM and publishes it to GitHub Releases.
5. **Bump downstream layers** in order:
   - `st2web`: set `"st2_version": "3.10.0+st3"` in `package.json`, push tag `v3.10.0+st3` to build/publish `.deb` and `.rpm` GitHub Release assets.
   - `st2-dockerfiles`: build/push runtime images for `ST2_VERSION=3.10.0+st3` (tagged `3.10.0-st3` + release tags on `ghcr.io/stackstorm-3/*`).
   - `stackstorm-k8s` / `st2-docker`: update `Chart.yaml` (`appVersion`, chart `version`) and image tags after Layer 3 images are pushed.

### 3. Bumping `master` to the Next Dev Cycle (e.g. `3.11dev+st3`)
1. On `stackstorm-3/st2:master`, update all 18 `__init__.py` files to `__version__ = "3.11dev+st3"` (keeping `dev` so `st2api/st2api/controllers/root.py` and `st2common/st2common/util/versioning.py` treat `master` as a dev build).
2. Add a fresh `in development` section at the top of `CHANGELOG.rst`.
3. Reset `pkg_release` default in `.github/workflows/build-packages.yaml` to `'1.st3'`.
4. Bump `st2auth_ldap/__init__.py`, `st2rbac_backend/__init__.py`, `st2web/package.json` (`st2_version`), and `st2-dockerfiles/Makefile` (`ST2_VERSION`) to `"3.11dev+st3"` (or `"3.11dev"` if untouched).
5. For patch releases (e.g. `3.10.1+st3`), cherry-pick fixes onto the `v3.10` branch, bump all 18 `__init__.py` files + `CHANGELOG.rst`, and push tag `v3.10.1+st3` (leave `master` on `3.11dev+st3`).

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
  - Unmodified mirrors (`orquesta`, `st2-auth-ldap`, `st2-auth-backend-pam`, `st2-auth-backend-flat-file` — all with active GitHub Actions workflows) fast-forward directly via GitHub's `merge-upstream` API; customized forks (`st2`, `st2-packages`, `st2-rbac-backend`, `st2web`, `st2-dockerfiles`, `st2packs-dockerfiles`, `st2packaging-dockerfiles`, `stackstorm-k8s`, `st2-docker`, `st2docs`) merge `StackStorm/<repo>:master` into `sync/upstream-master`, open a PR, auto-merge when required checks pass (if `auto_merge` is `true`), or open/update a GitHub Issue on merge conflicts.

---

## End-to-End Release Cycle (All Repositories)

Repositories must be built/released in dependency order from bottom to top:

```text
Layer 0: st2packaging-dockerfiles
            │ (ghcr.io/stackstorm-3/packaging{build,test,runner})
            ▼
Layer 1: orquesta, st2-auth-ldap, st2-auth-backend-pam, st2-auth-backend-flat-file, st2-rbac-backend
            │ (pulled by st2 / st2-packages via git URLs & lockfiles/st2.lock)
            ▼
Layer 2: st2 + st2-packages  ──► .deb / .rpm packages (GitHub Actions + Releases)
         st2web              ──► st2web .deb / .rpm packages (GitHub Actions + Releases)
         st2docs             ──► Sphinx HTML docs (GitHub Actions + GitHub Pages)
            │
            ▼
Layer 3: st2-dockerfiles       (per-service runtime images -> ghcr.io/stackstorm-3/*)
         st2packs-dockerfiles  (st2packs:builder / st2packs:runtime -> ghcr.io/stackstorm-3/st2packs)
            │
            ▼
Layer 4: stackstorm-k8s        (Helm chart; appVersion + values.yaml reference Layer 3 image tags)
         st2-docker            (Docker Compose; references Layer 3 image tags)
```

### Layer 0 — Build Harness Containers (`stackstorm-3/st2packaging-dockerfiles`)
- Defines `packagingbuild/{jammy,noble,rockylinux9,rockylinux10}`, `packagingtest/{jammy,noble,rockylinux9,rockylinux10}`, and `packagingrunner`.
- Built and pushed via `.github/workflows/docker.yaml` to `ghcr.io/stackstorm-3/packaging{build,test,runner}` on pushes to `master`, `v*.*.*` tags, and `workflow_dispatch`.

### Layer 1 — Core Python Libraries & Auth/RBAC Backends
- Repos: `orquesta`, `st2-auth-ldap`, `st2-auth-backend-pam`, `st2-auth-backend-flat-file`, `st2-rbac-backend`.
- Any changes here must be merged to `master` **before** cutting an `st2` release that depends on them.
- `stackstorm-3/st2` pulls `orquesta`, `st2-auth-ldap`, `st2-auth-backend-pam`, and `st2-rbac-backend` from `https://github.com/stackstorm-3/<repo>.git` (`requirements.txt`, `requirements-pants.txt`, `st2*/in-requirements.txt`, `contrib/runners/orquesta_runner/in-requirements.txt`, `lockfiles/st2.lock`).
- `stackstorm-3/st2-packages` also pins `st2-auth-backend-pam` from `stackstorm-3` in `packages/st2/in-requirements.txt`.
- `stackstorm-3/st2-rbac-backend` points `Makefile` (`ST2_REPO_URL`) to `stackstorm-3/st2.git` and updates execution/inquiry/endpoint RBAC unit tests for `ActionExecutionDB.liveaction_id` (passing `lint-and-unit-tests` across Python 3.10–3.12).
- If transitive dependencies or pinned revisions change in these repos, update/regenerate `lockfiles/st2.lock` in `st2` so Pants `Test` and `Lint` remain valid.

### Layer 2 — OS Packages (`st2` + `st2-packages`, `st2web`, and `st2docs`)
- **`st2` + `st2-packages` (Migrated to GitHub Actions)**:
  1. Ensure Layer 1 repos and `st2` `master` pass `Test`, `Lint`, and `Validate Pants Metadata`.
  2. `stackstorm-3/st2-packages` mirrors PR `#6403` unrooting (`User=st2`, `CacheDirectory=st2`, `HOME=/var/cache/st2`, `st2-setup-sudo`) in `packages/st2/{rpm,debian}` and removes unused `.circleci/config.yml` (keeping `.circle/` for `st2`'s `Build Packages`).
  3. For a dev/snapshot RPM, dispatch `.github/workflows/build-packages.yaml` on `master` (`3.10dev+st3`, release `1.st3`).
  4. For a real release, create a release branch/tag (e.g. `v3.10.0+st3`), bump `__version__` in all 18 `__init__.py` files from `3.10dev+st3` to `3.10.0+st3`, and push tag `v3.10.0+st3`.
  5. `Build Packages` builds/tests the packages using `stackstorm-3/st2-packages` and attaches `.rpm`/`.deb` assets to the GitHub Release.
- **`st2web` (Migrated to GitHub Actions)**:
  - Built with Node `20.8.1`, `lerna`, and `gulp`; `st2_version` is `"3.10dev+st3"` in `package.json` (`PKG_RELEASE=1.st3`).
  - Migrated off CircleCI (`.circleci/config.yml` removed) to `.github/workflows/build-packages.yaml`: runs lint + unit tests, builds & install-tests `.rpm` (`el10`, `el9`) and `.deb` (`jammy`, `noble`), uploads workflow artifacts, and publishes GitHub Release assets on `v*.*.*` tags.
- **`st2docs` (Migrated to GitHub Actions + GitHub Pages)**:
  - `version.txt` controls which `stackstorm-3/st2` branch `scripts/clone-st2.sh` and `Makefile` pull (`master` for `*dev`, `v<major>.<minor>` for release branches); `scripts/clone-orquesta.sh` pulls `stackstorm-3/orquesta:master`.
  - Migrated off CircleCI (`.circleci/config.yml` removed) to `.github/workflows/docs.yaml` (`Docs` / `build` + `deploy`), building Sphinx HTML docs and publishing to `https://stackstorm-3.github.io/st2docs/`.

### Layer 3 — Runtime Container Images (`st2-dockerfiles`, `st2packs-dockerfiles`)
- **`st2-dockerfiles` (Migrated to GitHub Actions & GHCR)**:
  - Builds the `st2` base image plus 11 service images (`st2actionrunner`, `st2api`, `st2auth`, `st2garbagecollector`, `st2notifier`, `st2rulesengine`, `st2scheduler`, `st2sensorcontainer`, `st2stream`, `st2timersengine`, `st2web`, `st2workflowengine`; `st2chatops` excluded by default).
  - Updated for `3.10` / `+st3` (`DOCKER_TAG=3.10dev-st3`, replacing `+` with `-` for OCI tag validity), non-PackageCloud `.deb` installation (fetching `stackstorm-3/st2` and `stackstorm-3/st2web` release assets, or falling back to building from source/packages on pre-release `master`), and publishing to `ghcr.io/stackstorm-3/*` via `.github/workflows/docker.yaml` (CircleCI removed).
  - Note: Newly created GHCR packages pushed by `GITHUB_TOKEN` default to private visibility until set to Public in GitHub Package Settings.
- **`st2packs-dockerfiles` (Migrated to GitHub Actions & GHCR)**:
  - Builds and pushes `ghcr.io/stackstorm-3/st2packs:builder` and `ghcr.io/stackstorm-3/st2packs:runtime` via `.github/workflows/docker.yaml` for Kubernetes pack installation/runtime initContainers.

### Layer 4 — Deployment Orchestration (`stackstorm-k8s`, `st2-docker`)
- **`stackstorm-k8s` (Helm chart, formerly `stackstorm-ha`)**:
  - Release **only after** Layer 3 container images for the target version are pushed.
  - `Chart.yaml` sets the chart `version` (`1.1.7`) and `appVersion` (`3.10dev-st3`, driving `image.tag`); `values.yaml` sets `image.repository: "ghcr.io/stackstorm-3"` and operator dependencies (`external-dns`, `valkey`, MongoDB Community Operator, RabbitMQ Cluster Operator).
  - Migrated off CircleCI (`.circleci/config.yml` removed) to GitHub Actions: `Lint` (`helm-lint`, `k8s-lint`), `Unit Tests` (`helm-unittest`), and `E2E Tests` (Minikube `v1.35.8`/`v1.36.4`/`v1.37.0` with MongoDB, RabbitMQ, and cert-manager operators; anonymous Minikube pulls require GHCR packages to be set Public).
- **`st2-docker` (Docker Compose)**:
  - References `ghcr.io/stackstorm-3/*` (`3.10dev-st3`, `st2chatops` commented out) in `docker-compose.yml` and `tests/st2tests.yaml`, and validates via `.github/workflows/st2-docker.yml` (`docker compose config` + smoke tests).

---

## Maintainer Checklist for Future Agents
1. **Syncing from upstream `StackStorm/*`**:
   - Merge upstream changes into `stackstorm-3/*` (never overwrite `master`).
   - Preserve `stackstorm-3/*` git URLs in `requirements.txt`, `requirements-pants.txt`, `st2auth/*requirements*.txt`, `st2common/*requirements*.txt`, `contrib/runners/orquesta_runner/*requirements*.txt`, `lockfiles/st2.lock`, and `st2-packages/packages/st2/in-requirements.txt`.
   - Preserve `3.10dev+st3` (or current `+st3` version) across all 18 `st2` `__init__.py` files, `st2web/package.json` (`st2_version`), `st2-dockerfiles/Makefile` (`ST2_VERSION`), `.github/workflows/build-packages.yaml`, the `test_formatters.py` `wcwidth` normalization, and the `submit-codecov-coverage.sh` guard.
2. **Config changes**: `Lint` (`st2-config-gen`) enforces **alphabetical order** of options inside every `[section]` of `conf/st2.conf.sample`.
3. **Lockfiles**: Any change to `requirements-pants.txt` must keep `lockfiles/st2.lock` in sync (`generated_with_requirements` and artifact entries).
4. **Public repo hygiene (CRITICAL)**: All `stackstorm-3` repositories (including `stackstorm-3/agents` and this `AGENTS.md`) are **public**. Never write or commit **any** private, corporate, or local-machine information—including tokens, secrets, local filesystem paths, internal hostnames/URLs, private emails, or non-public remotes. Verify git remotes point to `https://github.com/stackstorm-3/...` before pushing.
