# ADR-004: Docker Sandbox for Procedure Execution

**Status**: Accepted
**Date**: 2025-12-25
**Decision Makers**: speed

## Context

Procedures execute code, potentially AI-generated. Unbounded execution is a failure mode: agents could delete files, install malware, or corrupt the factory state.

## Decision

**Run procedures in Docker containers by default. Bare metal execution is opt-in for trusted, simple tasks.**

Container setup:
- Mount `/data/factory/runs/<run_id>` as workspace (read-write)
- Mount `specs/` and `ops/` as read-only
- No network by default (opt-in for LLM API calls)
- Resource limits (CPU, memory, time)
- Non-root user inside container

## Rationale

Docker provides:
- **Reproducibility**: Same environment every run
- **Isolation**: Procedures can't nuke the host
- **Resource control**: Prevent runaway jobs
- **Unattended operation**: Safe to leave running overnight

## Alternatives Considered

### Bare Metal Only
- **Pros**: Simplest, fastest iteration
- **Cons**: No isolation, reproducibility issues, unsafe for agents
- **Available as opt-in**: For quick debugging only

### VMs per Job
- **Pros**: Strongest isolation
- **Cons**: Slow startup, heavy resource overhead
- **Rejected**: Overkill for most jobs

### gVisor/Firecracker
- **Pros**: Better isolation than Docker
- **Cons**: More complex setup, less tooling
- **Deferred**: Consider if security requirements increase

## Consequences

- Slightly more setup (Dockerfiles, image management)
- Reproducible environments across runs
- Safe unattended operation
- Debugging requires entering container or inspecting logs

## Implementation

Base image for factory jobs:
```dockerfile
# ops/docker/factory-base.Dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    pytest \
    hypothesis \
    pyyaml \
    httpx

# Non-root user
RUN useradd -m factory
USER factory
WORKDIR /workspace

ENTRYPOINT ["python"]
```

Job execution wrapper:
```python
def run_in_container(job_spec: dict, run_id: str) -> int:
    return subprocess.run([
        "docker", "run", "--rm",
        "-v", f"/data/factory/runs/{run_id}:/workspace",
        "-v", f"{FACTORY_ROOT}/specs:/specs:ro",
        "-v", f"{FACTORY_ROOT}/ops:/ops:ro",
        "--cpus", str(job_spec.get("resources", {}).get("cpu", 4)),
        "--memory", job_spec.get("resources", {}).get("ram", "8g"),
        "--network", "none" if not job_spec.get("network") else "bridge",
        "factory-base:latest",
        "-m", job_spec["procedure"]
    ]).returncode
```
