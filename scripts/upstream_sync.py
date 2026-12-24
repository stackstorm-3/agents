#!/usr/bin/env python3
"""Sync stackstorm-3 repositories with upstream StackStorm repositories."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ORG = "stackstorm-3"
UPSTREAM_ORG = "StackStorm"

MIRROR_REPOS = [
    "orquesta",
    "st2-auth-ldap",
    "st2-auth-backend-pam",
    "st2-auth-backend-flat-file",
]

# Custom forks where upstream changes are merged via PR on sync/upstream-master.
# required_checks lists check-run names that must succeed before merging when
# GitHub branch protection / native auto-merge is not configured.
CUSTOM_REPOS: dict[str, dict[str, Any]] = {
    "st2": {
        "branch": "master",
        "required_checks": [
            "Merge OK (Tests)",
            "Merge OK (Lint)",
            "Make sure pants BUILD files are up-to-date",
        ],
    },
    "st2-packages": {
        "branch": "master",
        "required_checks": [],
    },
    "st2-rbac-backend": {
        "branch": "master",
        "required_checks": [
            "build-and-test-python (3.10)",
            "build-and-test-python (3.11)",
            "build-and-test-python (3.12)",
        ],
    },
    "st2web": {
        "branch": "master",
        "required_checks": [
            "Lint, Unit Tests & Build",
            "Build & Test Package (el10)",
            "Build & Test Package (el9)",
            "Build & Test Package (jammy)",
            "Build & Test Package (noble)",
        ],
    },
    "st2-dockerfiles": {
        "branch": "master",
        "required_checks": ["Build & Push (jammy)"],
    },
    "st2packs-dockerfiles": {
        "branch": "master",
        "required_checks": ["Build & Push st2packs Images"],
    },
    "st2packaging-dockerfiles": {
        "branch": "master",
        "required_checks": [
            "Build & Push packagingbuild (rockylinux10)",
            "Build & Push packagingbuild (rockylinux9)",
            "Build & Push packagingbuild (jammy)",
            "Build & Push packagingbuild (noble)",
            "Build & Push packagingtest (rockylinux10)",
            "Build & Push packagingtest (rockylinux9)",
            "Build & Push packagingtest (jammy)",
            "Build & Push packagingtest (noble)",
            "Build & Push packagingrunner",
        ],
    },
    "stackstorm-k8s": {
        "branch": "master",
        "required_checks": ["helm-lint", "k8s-lint", "helm-unittest"],
    },
    "st2-docker": {
        "branch": "master",
        "required_checks": ["docker-compose-lint"],
    },
    "st2docs": {
        "branch": "master",
        "required_checks": ["build"],
    },
}

SYNC_BRANCH = "sync/upstream-master"


def gh_api(
    token: str,
    path: str,
    method: str = "GET",
    body: dict[str, Any] | None = None,
) -> tuple[int, Any]:
    url = f"https://api.github.com{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "stackstorm-3-upstream-sync",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"message": raw}
        return exc.code, parsed


def run(
    cmd: list[str],
    cwd: Path | None = None,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=merged_env,
        text=True,
        capture_output=True,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def sync_mirror_repo(token: str, repo: str) -> str:
    status, info = gh_api(token, f"/repos/{ORG}/{repo}")
    if status != 200:
        raise RuntimeError(f"Failed to inspect {ORG}/{repo}: {status} {info}")
    branch = info.get("default_branch", "master")

    status, res = gh_api(
        token,
        f"/repos/{ORG}/{repo}/merge-upstream",
        method="POST",
        body={"branch": branch},
    )
    if status == 200:
        msg = res.get("message", "synced")
        merge_type = res.get("merge_type", "unknown")
        return f"mirror `{ORG}/{repo}:{branch}` -> {merge_type} ({msg})"
    if status == 409:
        return f"mirror `{ORG}/{repo}:{branch}` -> conflict on merge-upstream: {res}"
    raise RuntimeError(f"merge-upstream failed for {ORG}/{repo}: {status} {res}")


def upsert_conflict_issue(
    token: str, repo: str, commits_text: str, conflict_files: list[str]
) -> str:
    title = f"Upstream sync conflict: {UPSTREAM_ORG}/{repo}:master"
    files_md = "\n".join(f"- `{f}`" for f in conflict_files) or "- *(see git merge output)*"
    body = (
        f"Automated daily sync from `{UPSTREAM_ORG}/{repo}:master` into "
        f"`{ORG}/{repo}:master` hit merge conflicts.\n\n"
        f"### Conflicting Files\n{files_md}\n\n"
        f"### Pending Upstream Commits\n```\n{commits_text}\n```\n\n"
        f"Please resolve the conflict locally (merging `{UPSTREAM_ORG}/{repo}:master` "
        f"into `{ORG}/{repo}:master`—never force-resetting `master`) while preserving "
        f"`stackstorm-3` dependency URLs and `+st3` version stamps."
    )

    _, issues = gh_api(token, f"/repos/{ORG}/{repo}/issues?state=open&per_page=50")
    existing = next((i for i in (issues or []) if i.get("title") == title), None)
    if existing:
        num = existing["number"]
        gh_api(
            token,
            f"/repos/{ORG}/{repo}/issues/{num}",
            method="PATCH",
            body={"body": body},
        )
        return existing["html_url"]

    status, created = gh_api(
        token,
        f"/repos/{ORG}/{repo}/issues",
        method="POST",
        body={"title": title, "body": body},
    )
    if status not in (200, 201):
        raise RuntimeError(f"Failed to create issue on {ORG}/{repo}: {status} {created}")
    return created["html_url"]


def check_fork_invariants(repo: str, repo_dir: Path) -> tuple[list[str], list[str]]:
    auto_fixed: list[str] = []
    warnings: list[str] = []
    # Ensure CircleCI directories stay deleted if upstream added files under them
    if repo in (
        "st2",
        "stackstorm-k8s",
        "st2docs",
        "st2web",
        "st2-dockerfiles",
        "st2packs-dockerfiles",
        "st2packaging-dockerfiles",
    ):
        for circle_dir in (".circleci", ".circle"):
            p = repo_dir / circle_dir
            if p.exists():
                run(["git", "rm", "-rf", circle_dir], cwd=repo_dir)
                auto_fixed.append(f"Removed upstream additions under `{circle_dir}/`.")
    elif repo == "st2-packages":
        # Keep .circle/ (used by st2's build-packages.yaml), only remove .circleci/
        p = repo_dir / ".circleci"
        if p.exists():
            run(["git", "rm", "-rf", ".circleci"], cwd=repo_dir)
            auto_fixed.append("Removed upstream additions under `.circleci/`.")

    if repo == "st2":
        # Check __version__ stamp and stackstorm-3 URLs
        init_file = repo_dir / "st2common" / "st2common" / "__init__.py"
        if init_file.exists() and "+st3" not in init_file.read_text(encoding="utf-8"):
            warnings.append(
                "`st2common/st2common/__init__.py` does not contain `+st3`—verify version stamp before merging."
            )

        req_pants = repo_dir / "requirements-pants.txt"
        if req_pants.exists():
            txt = req_pants.read_text(encoding="utf-8")
            for pkg in ("orquesta", "st2-auth-ldap", "st2-auth-backend-pam", "st2-rbac-backend"):
                if f"github.com/{UPSTREAM_ORG}/{pkg}" in txt:
                    warnings.append(
                        f"`requirements-pants.txt` references `{UPSTREAM_ORG}/{pkg}` instead of `{ORG}/{pkg}`."
                    )

    if repo == "st2web":
        pkg_json = repo_dir / "package.json"
        if pkg_json.exists() and "+st3" not in pkg_json.read_text(encoding="utf-8"):
            warnings.append(
                "`package.json` does not contain `+st3` in `st2_version`—verify version stamp before merging."
            )

    status_proc = run(["git", "status", "--porcelain"], cwd=repo_dir)
    if status_proc.stdout.strip():
        run(
            ["git", "commit", "--amend", "--no-edit"],
            cwd=repo_dir,
        )
    return auto_fixed, warnings


def wait_for_pr_checks_and_merge(
    token: str, repo: str, pr_number: int, required_checks: list[str]
) -> str:
    if not required_checks:
        status, merged = gh_api(
            token,
            f"/repos/{ORG}/{repo}/pulls/{pr_number}/merge",
            method="PUT",
            body={"merge_method": "merge"},
        )
        if status == 200:
            gh_api(token, f"/repos/{ORG}/{repo}/git/refs/heads/{SYNC_BRANCH}", method="DELETE")
            return f"merged PR #{pr_number} immediately (no required checks)"
        return f"PR #{pr_number} left open (merge returned {status}: {merged})"

    _, pr = gh_api(token, f"/repos/{ORG}/{repo}/pulls/{pr_number}")
    head_sha = pr["head"]["sha"]
    deadline = time.monotonic() + 45 * 60

    while time.monotonic() < deadline:
        _, check_runs = gh_api(
            token, f"/repos/{ORG}/{repo}/commits/{head_sha}/check-runs?per_page=100"
        )
        runs_by_name = {
            cr["name"]: cr for cr in (check_runs or {}).get("check_runs", [])
        }
        missing = [c for c in required_checks if c not in runs_by_name]
        in_progress = [
            c
            for c in required_checks
            if c in runs_by_name and runs_by_name[c]["status"] != "completed"
        ]
        failed = [
            c
            for c in required_checks
            if c in runs_by_name
            and runs_by_name[c]["status"] == "completed"
            and runs_by_name[c]["conclusion"] not in ("success", "neutral", "skipped")
        ]
        if failed:
            return f"PR #{pr_number} left open; required check(s) failed: {', '.join(failed)}"
        if not missing and not in_progress:
            status, merged = gh_api(
                token,
                f"/repos/{ORG}/{repo}/pulls/{pr_number}/merge",
                method="PUT",
                body={"merge_method": "merge"},
            )
            if status == 200:
                gh_api(
                    token,
                    f"/repos/{ORG}/{repo}/git/refs/heads/{SYNC_BRANCH}",
                    method="DELETE",
                )
                return f"PR #{pr_number} passed checks and auto-merged"
            return f"PR #{pr_number} checks passed, but merge returned {status}: {merged}"
        time.sleep(30)

    return f"PR #{pr_number} left open (timed out waiting 45m for checks)"


def sync_custom_repo(token: str, repo: str, auto_merge: bool) -> str:
    cfg = CUSTOM_REPOS[repo]
    branch = cfg["branch"]
    required_checks: list[str] = cfg["required_checks"]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo_dir = Path(tmp) / repo
        origin_url = f"https://x-access-token:{token}@github.com/{ORG}/{repo}.git"
        upstream_url = f"https://github.com/{UPSTREAM_ORG}/{repo}.git"

        run(["git", "clone", "--branch", branch, origin_url, str(repo_dir)])
        run(["git", "config", "user.name", "stackstorm-3-sync[bot]"], cwd=repo_dir)
        run(
            ["git", "config", "user.email", "stackstorm-3-sync[bot]@users.noreply.github.com"],
            cwd=repo_dir,
        )
        run(["git", "remote", "add", "upstream", upstream_url], cwd=repo_dir)
        run(["git", "fetch", "upstream", branch], cwd=repo_dir)

        anc = run(
            ["git", "merge-base", "--is-ancestor", f"upstream/{branch}", f"origin/{branch}"],
            cwd=repo_dir,
            check=False,
        )
        if anc.returncode == 0:
            return f"custom `{ORG}/{repo}:{branch}` -> already up to date"

        commits_proc = run(
            ["git", "log", "--oneline", "-n", "30", f"origin/{branch}..upstream/{branch}"],
            cwd=repo_dir,
        )
        commits_text = commits_proc.stdout.strip()

        run(["git", "checkout", "-B", SYNC_BRANCH, f"origin/{branch}"], cwd=repo_dir)
        merge_proc = run(
            [
                "git",
                "merge",
                "--no-ff",
                "-m",
                f"Merge upstream {UPSTREAM_ORG}/{repo}:{branch}",
                f"upstream/{branch}",
            ],
            cwd=repo_dir,
            check=False,
        )

        if merge_proc.returncode != 0:
            diff_proc = run(
                ["git", "diff", "--name-only", "--diff-filter=U"],
                cwd=repo_dir,
                check=False,
            )
            conflict_files = [
                line.strip() for line in diff_proc.stdout.splitlines() if line.strip()
            ]
            run(["git", "merge", "--abort"], cwd=repo_dir, check=False)
            issue_url = upsert_conflict_issue(token, repo, commits_text, conflict_files)
            return f"custom `{ORG}/{repo}:{branch}` -> CONFLICT (issue: {issue_url})"

        auto_fixed, warnings = check_fork_invariants(repo, repo_dir)
        run(["git", "push", "--force", "origin", SYNC_BRANCH], cwd=repo_dir)

        fix_block = ""
        if auto_fixed:
            fix_items = "\n".join(f"- {w}" for w in auto_fixed)
            fix_block = f"\n### Automated Cleanups Applied\n{fix_items}\n"

        warn_block = ""
        if warnings:
            warn_items = "\n".join(f"- {w}" for w in warnings)
            warn_block = f"\n### Automated Invariant Warnings\n{warn_items}\n"

        pr_title = f"Sync upstream {UPSTREAM_ORG}/{repo}:{branch}"
        pr_body = (
            f"Automated sync of `{UPSTREAM_ORG}/{repo}:{branch}` into `{ORG}/{repo}:{branch}`.\n\n"
            f"### Upstream Commits\n```\n{commits_text}\n```\n"
            f"{fix_block}"
            f"{warn_block}"
        )

        _, existing_prs = gh_api(
            token, f"/repos/{ORG}/{repo}/pulls?state=open&head={ORG}:{SYNC_BRANCH}"
        )
        if existing_prs:
            pr_number = existing_prs[0]["number"]
            pr_url = existing_prs[0]["html_url"]
            gh_api(
                token,
                f"/repos/{ORG}/{repo}/pulls/{pr_number}",
                method="PATCH",
                body={"title": pr_title, "body": pr_body},
            )
        else:
            status, created_pr = gh_api(
                token,
                f"/repos/{ORG}/{repo}/pulls",
                method="POST",
                body={
                    "title": pr_title,
                    "head": SYNC_BRANCH,
                    "base": branch,
                    "body": pr_body,
                },
            )
            if status not in (200, 201):
                raise RuntimeError(f"Failed to create PR on {ORG}/{repo}: {status} {created_pr}")
            pr_number = created_pr["number"]
            pr_url = created_pr["html_url"]

        if not auto_merge or warnings:
            reason = "invariant warning requires review" if warnings else "manual merge mode"
            return f"custom `{ORG}/{repo}:{branch}` -> PR #{pr_number} opened ({reason}): {pr_url}"

        merge_outcome = wait_for_pr_checks_and_merge(token, repo, pr_number, required_checks)
        return f"custom `{ORG}/{repo}:{branch}` -> {merge_outcome} ({pr_url})"


def main() -> int:
    token = os.environ.get("STACKSTORM3_SYNC_TOKEN", "").strip()
    if not token:
        print("ERROR: STACKSTORM3_SYNC_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    auto_merge = os.environ.get("AUTO_MERGE", "true").lower() == "true"
    only_repo = os.environ.get("ONLY_REPO", "").strip()

    results: list[str] = []
    errors: list[str] = []

    for repo in MIRROR_REPOS:
        if only_repo and repo != only_repo:
            continue
        try:
            results.append(sync_mirror_repo(token, repo))
        except Exception as exc:
            errors.append(f"mirror `{ORG}/{repo}` -> ERROR: {exc}")

    for repo in CUSTOM_REPOS:
        if only_repo and repo != only_repo:
            continue
        try:
            results.append(sync_custom_repo(token, repo, auto_merge=auto_merge))
        except Exception as exc:
            errors.append(f"custom `{ORG}/{repo}` -> ERROR: {exc}")

    summary_lines = ["## Upstream Sync Summary", ""]
    summary_lines.extend(f"- {line}" for line in results)
    if errors:
        summary_lines.append("")
        summary_lines.append("### Errors")
        summary_lines.extend(f"- {line}" for line in errors)

    summary = "\n".join(summary_lines)
    print(summary)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fp:
            fp.write(summary + "\n")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
