# ADR-005: Ray Deferred (Optional, Not Required)

**Status**: Accepted
**Date**: 2025-12-25
**Decision Makers**: speed

## Context

The factory needs to scale from single-node (PC-1) to multi-node (GPU cluster). Ray is the obvious choice for distributed ML workloads, but it adds complexity.

## Decision

**Start with local Python runner. Add Ray when multi-node or heavy parallel scheduling justifies the cost.**

The job schema is designed to be executor-agnostic:
```yaml
job_name: build_context_bench
resources:
  gpu: 1
  cpu: 8
  ram_gb: 16
```

This schema works with:
- Local runner (now)
- Ray (later)
- Any future executor

## Rationale

- **Avoid premature platform building**: Ray is powerful but adds learning curve
- **Interfaces stay stable**: Job specs don't change when executor changes
- **Simpler debugging**: Local execution is easier to inspect
- **Ray is additive**: Can add without rewriting existing jobs

## When to Add Ray

Add Ray when ANY of these become true:
- [ ] Need parallel sweeps across >4 configurations
- [ ] Have multiple GPU nodes to coordinate
- [ ] Need fractional GPU scheduling
- [ ] Job queuing becomes manual bottleneck

## Alternatives Considered

### Ray First
- **Pros**: Future-proof, powerful scheduler
- **Cons**: Complexity before benefit, slower iteration
- **Rejected for now**: Premature optimization

### Docker Swarm
- **Pros**: Simpler than Ray, good for containers
- **Cons**: Not ML-native, weak GPU support, maintenance mode
- **Rejected**: Ray is better when we need distribution

### Kubernetes
- **Pros**: Industry standard, scalable
- **Cons**: Massive complexity, overkill for <10 nodes
- **Rejected**: We said "no K8s-first infrastructure"

### Celery/RQ
- **Pros**: Simple task queues
- **Cons**: Not ML-aware, no GPU scheduling
- **Rejected**: Ray is better for our use case

## Consequences

- Start simple, scale deliberately
- Job specs remain executor-agnostic
- Migration to Ray is a backend swap, not a rewrite

## Implementation Path

Stage 1 (now):
```python
# Local runner
def run_job(job_spec):
    subprocess.run(["python", job_spec["procedure"]])
```

Stage 2 (when needed):
```python
# Ray runner
import ray

@ray.remote(num_gpus=1)
def run_job(job_spec):
    # Same job spec, different executor
    exec(open(job_spec["procedure"]).read())
```

The job YAML doesn't change.
