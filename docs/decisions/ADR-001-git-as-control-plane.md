# ADR-001: Git as Control Plane, Not Payload Plane

**Status**: Accepted
**Date**: 2025-12-25
**Decision Makers**: speed

## Context

The AI Factory needs a source of truth for specs, tasks, decisions, and artifact metadata. We must choose where to store:
- Textual artifacts (specs, docs, configs)
- Large artifacts (run outputs, datasets, models, logs)

## Decision

**Git stores specs/docs/pointers. Large artifacts live in `/data/factory` (later S3/MinIO).**

### What goes in Git:
- Specs (`specs/*.yaml`)
- Task definitions (`tasks/*.yaml`)
- Procedure code (`ops/procedures/*.py`)
- Eval suite definitions (`ops/eval/*.yaml`)
- Trace manifests (pointers to full traces)
- ADRs and documentation
- Artifact metadata (hashes, locations, not content)

### What stays OUT of Git:
- Run outputs (`/data/factory/runs/`)
- Datasets (`/data/factory/datasets/`)
- Model weights (`/data/factory/models/`)
- Full trace logs (`/data/factory/runs/<id>/trace.jsonl`)
- Cache (`/data/factory/cache/`)

## Alternatives Considered

### Git LFS for Everything
- **Pros**: Single repo, simpler mental model
- **Cons**: Merge conflicts on binary files, repo bloat, slow clones, collaboration pain
- **Rejected**: Does not scale past small teams

### Notion/Confluence as Brain
- **Pros**: Better UI for humans
- **Cons**: Not agent-operable, not diffable, no audit trail at line level
- **Rejected**: Breaks "everything provable" invariant

### DVC (Data Version Control)
- **Pros**: Designed for ML artifacts
- **Cons**: Another tool, learning curve, less flexible than raw paths
- **Considered for later**: May add for dataset versioning

## Consequences

- Must maintain pointer/metadata discipline (artifact refs in Git must be valid)
- `/data/factory` must have backup/sync strategy
- Migration to cloud storage is path-compatible (same structure)

## Implementation

```bash
# .gitignore at repo root
/data/
*.pyc
__pycache__/
.env
*.log
```

Artifacts in Git reference payloads via:
```yaml
artifact_ref:
  type: run_output
  location: /data/factory/runs/2025-12-25T1412Z_abc123/outputs/
  hash: sha256:abcd1234...
```
