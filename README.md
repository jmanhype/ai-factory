# AI Factory Workspace

Git-native control plane for manufacturing OSS repository artifacts.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      AI Factory OS                               │
├─────────────────────────────────────────────────────────────────┤
│  Layer 6: Artifacts    │ repos/ - The manufactured products     │
│  Layer 5: Promotion    │ ops/promotion/ - Gates and workflows   │
│  Layer 4: Evaluation   │ ops/eval/ - Truth machine              │
│  Layer 3: Trace        │ ops/traces/ - What happened            │
│  Layer 2: Execution    │ ops/procedures/ - How to build         │
│  Layer 1: Specs        │ specs/ - What to build                 │
│  Layer 0: Tasks        │ tasks/ - Work orders                   │
└─────────────────────────────────────────────────────────────────┘
```

## Invariants

1. **Everything provable**: Tests + benchmarks + traces + reproducible metadata
2. **Git = control plane**: Specs/docs/pointers in Git; payloads in /data
3. **No promotion without gates**: You ship passed thresholds, not vibes
4. **Every run yields trace**: No trace = can't improve systematically
5. **Stable interfaces**: Swap backends without rewriting workflows

## Directory Structure

```
factory-workspace/
├── docs/
│   ├── decisions/     # Architecture Decision Records (ADRs)
│   ├── specs/         # Human-readable specifications
│   ├── research/      # Notes and findings
│   ├── releases/      # Release notes
│   └── runbooks/      # Operational guides
├── specs/             # Machine-readable specs (WHAT)
├── tasks/             # Work orders (Beads format)
├── ops/
│   ├── procedures/    # Execution scripts (HOW)
│   ├── eval/          # Evaluation suite definitions
│   ├── promotion/     # Promotion rules
│   └── traces/        # Run manifests (pointers)
├── repos/             # Git worktrees to artifact repos
└── artifacts/         # Metadata pointers (no blobs)
```

## Data Storage (Outside Git)

```
/data/factory/
├── runs/              # Run outputs (timestamped)
│   └── 2025-12-25T1412Z_job_abc123/
│       ├── inputs/
│       ├── outputs/
│       ├── logs/
│       ├── metrics.json
│       └── trace.json
├── datasets/          # Versioned datasets
├── models/            # Model weights/checkpoints
└── cache/             # LLM response cache
```

## Quick Start

```bash
# 1. Set up environment
export FACTORY_ROOT=/srv/factory-workspace
export DATA_ROOT=/data/factory

# 2. Create data directories
mkdir -p $DATA_ROOT/{runs,datasets,models,cache}

# 3. Run first factory job
python -m ops.runner run tasks/001-bootstrap-context-bench.yaml

# 4. Check run status
python -m ops.runner list
```

## Key Decisions

See `docs/decisions/` for Architecture Decision Records:

- **ADR-001**: Git as control plane, not payload
- **ADR-002**: PR-based promotion (even solo)
- **ADR-003**: Spec-driven artifact definitions
- **ADR-004**: Docker sandbox for execution
- **ADR-005**: Ray deferred (optional, not required)

## First Artifact: context-bench

The benchmark suite is the first flagship artifact:

1. **Spec**: `specs/context-bench.yaml`
2. **Task**: `tasks/001-bootstrap-context-bench.yaml`
3. **Procedure**: `ops/procedures/bootstrap_context_bench.py`
4. **Eval**: `ops/eval/context-bench-suite.yaml`
5. **Promotion**: `ops/promotion/context-bench-rules.yaml`

## Scaling Path

| Stage | Description | Changes |
|-------|-------------|---------|
| 1 | PC-1 only | Local runner, local storage |
| 2 | Multi-GPU | Add Ray single-node |
| 3 | Multi-node | ZimaBoard head + GPU workers |
| 4 | Hybrid | Burst to cloud compute |

The job interface stays stable across all stages.

## License

MIT
