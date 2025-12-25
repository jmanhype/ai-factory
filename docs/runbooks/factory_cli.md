# factory CLI contract (v0.1.1)

This document defines the minimum stable command surface area for the AI Factory.

## Global behavior

- All commands accept:
  - `--workspace <path>` (default: cwd)
  - `--data-root <path>` (default: `$FACTORY_DATA_ROOT` or `/data/factory`)
  - `--json` (machine-readable output; prints JSON to stdout)
  - `--log-level debug|info|warn|error`

- Secrets (API keys, tokens) must never be written to:
  - stdout (in `--json` mode either)
  - traces
  - manifests
  - payload files

## Exit codes (contract)

| Code | Meaning |
|------|---------|
| `0` | Success |
| `2` | One or more gates failed |
| `3` | Invalid inputs (schema, missing file, bad args) |
| `4` | Execution error (unexpected exception) |
| `5` | Promotion refused (not eligible, dirty worktree, merge conflict) |

## Commands

### 1) factory run

Runs a task, writes payload evidence, writes manifest pointer, and (optionally) prepares a promotion branch.

**Command:**
```bash
factory run --task tasks/<task>.yaml [--run-id <id>] [--backend local|docker] [--replay live|replay|strict]
```

**Required outputs:**
- Payload directory: `<data-root>/runs/<run_id>/...`
- Manifest pointer: `<workspace>/artifacts/runs/<run_id>.json`

**Required manifest fields:**
- `workspace.git_sha` must be the workspace OS sha at run start
- `spec/task` must include `path` and `git_sha`
- `gates[]` must contain at minimum `unit_tests` (if artifact repo), `harness_deterministic`, `results_replayable` (if applicable)

**Flags:**
| Flag | Description |
|------|-------------|
| `--run-id <id>` | User-supplied run id; otherwise generated |
| `--backend local\|docker` | `local`: executes directly, `docker`: executes inside container |
| `--replay live\|replay\|strict` | `live`: network allowed, `replay`: prefer cache, `strict`: cache-only |

**Side effects (when repo artifacts involved):**
- Creates an artifact repo worktree branch: `promote/<run_id>`
- Commits changes with message containing `run_id`

**Human output:**
- Prints `run_id`
- Prints gate summary

**JSON output (`--json`):**
- Prints compact object including: run_id, status, manifest_path, payload_uri, gates summary, promotion eligible

---

### 2) factory replay

Replays a previous run using payload pointers.

**Command:**
```bash
factory replay --run-id <run_id> [--strict]
```

**Behavior:**
- Loads manifest from `artifacts/runs/<run_id>.json`
- Executes procedure in replay mode using cache
- Writes a new payload run directory (new run_id)

---

### 3) factory promote

Turns an eligible run into a PR/merge/tag.

**Command:**
```bash
factory promote --run-id <run_id> [--open-pr] [--merge] [--tag vX.Y.Z]
```

**Rules:**
- Refuses if `promotion.eligible != true`
- Refuses if artifact repo worktree is dirty
- Refuses if `gates` contain `fail`/`error`

**Actions:**
| Flag | Action |
|------|--------|
| `--open-pr` | Open PR for branch `promote/<run_id>` |
| `--merge` | Merge PR (or merge branch locally) onto main |
| `--tag` | Create annotated tag on merge commit |

**Manifest updates:**
- Writes back PR URL, merge commit, release tag, tagged_at

---

### 4) factory inspect

Inspects manifests quickly.

**Command:**
```bash
factory inspect --run-id <run_id> [--show gates|payload|repo|all]
```

---

## Environment variables (contract)

| Variable | Description |
|----------|-------------|
| `FACTORY_DATA_ROOT` | Default data root (payload plane) |
| `FACTORY_REPLAY_MODE` | Default replay mode (`live\|replay\|strict`) |
| `FACTORY_NO_NETWORK=1` | Hard kill-switch for network access |

---

## Gate naming convention

Standard gate names that CI and promotion expect:

| Gate | Description | Required |
|------|-------------|----------|
| `unit_tests` | pytest passes | Yes (if code artifact) |
| `lint_format` | ruff/black passes | Optional |
| `harness_deterministic` | Same inputs → same outputs | Yes (benchmarks) |
| `results_replayable` | Strict replay works | Yes (benchmarks) |
| `structure_valid` | Required files exist | Yes |
| `docs_complete` | Documentation meets threshold | Optional |
