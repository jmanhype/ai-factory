# Run Manifest Schemas

Pydantic v2 models and JSON Schema for run manifests - the pointers from Git to payload evidence.

## Philosophy

> **Control plane in Git, payloads in /data.**

Run manifests are small, diffable JSON/YAML files that:
- Point to large payloads stored outside Git
- Record gate results and promotion state
- Enable reproducibility and auditability

## Schema Files

| File | Purpose |
|------|---------|
| `ops/schemas/run_manifest.py` | Pydantic v2 models |
| `ops/schemas/run_manifest.schema.json` | JSON Schema for validation |
| `ops/schemas/validate_manifest.py` | CLI validator tool |

## Core Models

### RunManifest

The top-level manifest structure:

```python
from ops.schemas import RunManifest

manifest = RunManifest(
    manifest_version="0.1.1",
    run_id="20251225T070910Z_bootstrap-context-bench_75cf5d76",
    created_at=datetime.now(),
    ended_at=datetime.now(),
    status="success",

    workspace=GitRef(repo="ai-factory", git_sha="abc123"),
    spec=RefWithPath(path="specs/context-bench.yaml", git_sha="abc123"),
    task=RefWithPath(path="tasks/001.yaml", git_sha="abc123"),
    procedure=ProcedureRef(name="bootstrap", version="0.1.0"),
    payload=PayloadRef(
        data_root_env="FACTORY_DATA_ROOT",
        relpath="runs/20251225T.../",
        uri="file:///data/factory/runs/...",
    ),

    gates=[
        GateResult(name="structure_valid", status="pass"),
        GateResult(name="tests_pass", status="pass"),
    ],
    promotion=PromotionState(eligible=True, merged=False),

    # Optional fields
    artifact_repo=None,
    prompt_config=None,
    environment=None,
    extensions=None,
)
```

### RunManifest Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `manifest_version` | `str` | Yes | Schema version (e.g., "0.1.1") |
| `run_id` | `str` | Yes | Unique run identifier |
| `created_at` | `datetime` | Yes | Run start time |
| `ended_at` | `datetime` | No | Run end time |
| `status` | `RunStatus` | No | "success", "failed", "error" |
| `workspace` | `GitRef` | Yes | Workspace repo state |
| `spec` | `RefWithPath` | Yes | Spec file reference |
| `task` | `RefWithPath` | Yes | Task file reference |
| `procedure` | `ProcedureRef` | Yes | Procedure reference |
| `payload` | `PayloadRef` | Yes | Payload location |
| `artifact_repo` | `ArtifactRepoRef` | No | Output repo reference |
| `prompt_config` | `PromptConfig` | No | Protocol configuration |
| `gates` | `List[GateResult]` | Yes | Gate results (min 1) |
| `promotion` | `PromotionState` | Yes | Promotion eligibility |
| `environment` | `Dict` | No | Environment metadata |
| `extensions` | `Dict` | No | Custom extensions |

### RunManifest Methods

```python
# Check if run can be promoted
manifest.is_promotable()  # True if eligible and all gates pass/skip

# Get gate status counts
manifest.gate_summary()  # {"pass": 2, "fail": 0, "skip": 0, "error": 0}
```

## Reference Types

### GitRef

Reference to a Git repository state:

```python
from ops.schemas import GitRef

ref = GitRef(
    repo="ai-factory",           # Repository name
    git_sha="abc123def",         # Commit SHA (7-40 chars)
    remote="origin",             # Optional remote name
)
```

### RefWithPath

Reference to a file within a repository:

```python
from ops.schemas import RefWithPath

ref = RefWithPath(
    path="specs/context-bench.yaml",  # File path
    git_sha="abc123def",              # Commit SHA
)
```

### ProcedureRef

Reference to an execution procedure:

```python
from ops.schemas import ProcedureRef

ref = ProcedureRef(
    name="bootstrap_context_bench",   # Procedure name
    version="0.1.0",                  # Procedure version
    entrypoint="run",                 # Optional entry function
)
```

### PayloadRef

Reference to payload storage:

```python
from ops.schemas import PayloadRef, PayloadFiles

ref = PayloadRef(
    data_root_env="FACTORY_DATA_ROOT",                    # Env var for root
    relpath="runs/20251225T070910Z.../",                 # Relative path
    uri="file:///data/factory/runs/20251225T070910Z.../", # Full URI
    files=PayloadFiles(
        trace="trace.json",
        metrics="metrics.json",
        report="report.html",
        env_lock="env.lock",
    ),
)
```

### ArtifactRepoRef

Reference to an output artifact repository:

```python
from ops.schemas import ArtifactRepoRef

ref = ArtifactRepoRef(
    name="context-bench",                    # Repo name
    worktree_path="repos/context-bench",     # Local worktree
    remote="git@github.com:org/context-bench", # Remote URL
    branch="promote/20251225T...",           # Branch name
    commit_sha="abc123def",                  # Commit SHA
)
```

## Gate Types

### GateResult

Result of a single gate check:

```python
from ops.schemas import GateResult

result = GateResult(
    name="tests_pass",           # Gate name
    status="pass",               # pass|fail|skip|error
    duration_ms=1234,            # Optional execution time
    details={                    # Optional metadata
        "tests_run": 15,
        "tests_passed": 15,
    },
)
```

### GateStatus

```python
from ops.schemas.run_manifest import GateStatus
# Literal["pass", "fail", "skip", "error"]
```

## Promotion Types

### PromotionState

Tracks promotion lifecycle:

```python
from ops.schemas import PromotionState

state = PromotionState(
    eligible=True,                    # Can be promoted
    pr_url="https://github.com/...",  # PR URL (after open)
    merged=False,                     # Has been merged
    release_tag="v1.0.0",             # Release tag (if any)
    merge_commit_sha="abc123",        # Merge commit
    tagged_at=datetime.now(),         # When tagged
)
```

## Protocol Types

### PromptConfig

Configuration applied to prompts:

```python
from ops.schemas import PromptConfig, ProtocolRef

config = PromptConfig(
    protocols_used=[
        ProtocolRef(
            protocol_id="solver_backed",
            version="0.1.3",
            path="ops/protocols/reasoning/solver_backed.v0.1.3.yaml",
            instruction_hash="sha256:...",
        ),
    ],
    decoy_removed=True,
    nondeterminism_disabled=True,
    replay_mode="strict",
)
```

### ProtocolRef

Reference to a reasoning protocol:

```python
from ops.schemas import ProtocolRef

ref = ProtocolRef(
    protocol_id="solver_backed",
    version="0.1.3",
    path="ops/protocols/reasoning/solver_backed.v0.1.3.yaml",
    instruction_hash="sha256:abc123...",  # Integrity check
)
```

## Validation

### Pydantic Validation

```python
from ops.schemas import RunManifest
from pydantic import ValidationError

try:
    manifest = RunManifest.model_validate(data)
except ValidationError as e:
    print(e.errors())
```

### JSON Schema Validation

```python
from ops.schemas.validate_manifest import validate_manifest
from pathlib import Path

valid, errors = validate_manifest(Path("manifest.json"))
if not valid:
    for error in errors:
        print(error)
```

### CLI Validation

```bash
# Validate single manifest
python -m ops.schemas.validate_manifest artifacts/runs/abc123.json

# Validate all manifests
python -m ops.schemas.validate_manifest --all

# JSON output
python -m ops.schemas.validate_manifest --all --json
```

## Version History

| Version | Changes |
|---------|---------|
| 0.1.0 | Initial schema |
| 0.1.1 | Added `status`, `ended_at`, `artifact_repo` |
| 0.1.2 | Added `prompt_config` with `ProtocolRef` |

## Best Practices

1. **Use semantic versioning** for `manifest_version`
2. **Generate run_id** with timestamp + job name + random suffix
3. **Always include at least one gate** in `gates` array
4. **Set promotion.eligible based on gates** - eligible only if promotable
5. **Use relative paths** in `payload.relpath` for portability
6. **Include instruction_hash** for protocol integrity verification
