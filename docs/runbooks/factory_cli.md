# factory CLI contract (v0.1.1)

This document defines the minimum stable command surface area for the AI Factory.

## Global behavior

- All commands accept:
  - `--workspace <path>` (default: cwd or `$FACTORY_ROOT`)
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
| `1` | General error |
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
- Payload directory: `<data-root>/runs/<run_id>/`
  - `trace.json` - Full execution trace
  - `metrics.json` - Extracted metrics
  - `logs/` - Execution logs
  - `inputs/` - Frozen inputs
  - `outputs/` - Generated artifacts
- Manifest pointer: `<workspace>/artifacts/runs/<run_id>.json`

**Required manifest fields:**
- `manifest_version`: Schema version (e.g., "0.1.1")
- `run_id`: Unique run identifier
- `created_at`: ISO 8601 timestamp
- `workspace.git_sha`: Workspace commit at run start
- `spec.path` + `spec.git_sha`: Spec file reference
- `task.path` + `task.git_sha`: Task file reference
- `procedure.name` + `procedure.version`: Procedure reference
- `payload.uri`: Canonical payload location
- `gates[]`: At minimum `structure_valid`, gate results
- `promotion.eligible`: Boolean promotion eligibility

**Flags:**
| Flag | Description |
|------|-------------|
| `--run-id <id>` | User-supplied run id; otherwise generated |
| `--backend local\|docker` | Execution backend (docker is sandboxed) |
| `--replay live\|replay\|strict` | Cache behavior (strict = cache-only) |

**Side effects (when repo artifacts involved):**
- Creates artifact repo worktree branch: `promote/<run_id>`
- Commits changes with message containing `run_id`

---

### 2) factory replay

Replays a previous run using payload pointers.

**Command:**
```bash
factory replay --run-id <run_id> [--strict]
```

**Behavior:**
1. Loads manifest from `artifacts/runs/<run_id>.json`
2. Rehydrates environment from `payload.files.env_lock`
3. Executes procedure in replay mode using cached inputs
4. Writes a new payload run directory (new run_id)
5. Compares outputs vs original (if `--strict`)

**Use cases:**
- Debugging failed runs
- Verifying reproducibility
- Regression testing

---

### 3) factory promote

Turns an eligible run into a PR/merge/tag.

**Command:**
```bash
factory promote --run-id <run_id> [--open-pr] [--merge] [--tag vX.Y.Z]
```

**Prerequisites (will refuse if not met):**
- `promotion.eligible == true`
- All `gates[].status` are `pass` or `skip`
- Artifact repo worktree is clean (no uncommitted changes)
- No merge conflicts with target branch

**Actions:**
| Flag | Action |
|------|--------|
| `--open-pr` | Opens PR for branch `promote/<run_id>` |
| `--merge` | Merges PR (or branch locally) onto main |
| `--tag vX.Y.Z` | Creates annotated tag on merge commit |

**Manifest updates after promotion:**
- `promotion.pr_url`: PR URL (if opened)
- `promotion.merged`: true (after merge)
- `promotion.release_tag`: Tag name (if tagged)
- `promotion.merge_commit_sha`: Merge commit
- `promotion.tagged_at`: Tag timestamp

---

### 4) factory inspect

Inspects manifests quickly.

**Command:**
```bash
factory inspect --run-id <run_id> [--show gates|payload|repo|all]
```

**Output modes:**
| Mode | Shows |
|------|-------|
| `gates` | Gate results summary |
| `payload` | Payload location and files |
| `repo` | Artifact repo reference |
| `all` | Full manifest |

---

### 5) factory validate

Validates manifests against schema.

**Command:**
```bash
factory validate --run-id <run_id>
factory validate --all
```

**Behavior:**
- Validates manifest against JSON Schema
- Reports schema violations
- Exit code 0 if valid, 1 if invalid

---

## Environment variables (contract)

| Variable | Purpose | Default |
|----------|---------|---------|
| `FACTORY_ROOT` | Workspace root | `/srv/factory-workspace` |
| `FACTORY_DATA_ROOT` | Payload storage root | `/data/factory` |
| `FACTORY_REPLAY_MODE` | Default replay mode | `live` |
| `FACTORY_NO_NETWORK` | Hard network kill-switch | `0` |
| `FACTORY_BACKEND` | Default execution backend | `local` |

---

## Manifest schema reference

See `ops/schemas/run_manifest.schema.json` for the full JSON Schema.

Key types:
- `GitRef`: `{repo, git_sha, remote?}`
- `RefWithPath`: `{path, git_sha}`
- `GateResult`: `{name, status, duration_ms?, details?}`
- `PromotionState`: `{eligible, pr_url?, merged, release_tag?, ...}`

---

## Stability guarantees

**Stable (will not break):**
- Command names: `run`, `replay`, `promote`, `inspect`, `validate`
- Exit codes
- Manifest required fields
- Environment variable names

**Unstable (may change):**
- Additional flags
- Output formatting (non-JSON mode)
- New manifest optional fields
- New commands

---

*Last updated: 2025-12-25*
*Version: 0.1.1*
