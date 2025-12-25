# AI Factory

Git-native control plane for manufacturing OSS repository artifacts with provable quality gates.

## What is AI Factory?

AI Factory is an **artifact manufacturing system** where:
- **Specifications** define WHAT to build
- **Procedures** define HOW to build it
- **Gates** enforce quality before promotion
- **Git** serves as the control plane (code, specs, pointers)
- **Payload plane** stores large artifacts outside Git

Think of it as CI/CD for AI-assisted software creation, where every artifact is traceable, reproducible, and promotion-gated.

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

### Control Plane vs Payload Plane

| Control Plane (Git) | Payload Plane (/data) |
|---------------------|----------------------|
| Specs, docs, code | Large outputs |
| Run manifest pointers | Traces, logs, metrics |
| Promotion metadata | Model weights |
| Small, diffable | Large, append-only |

## Quick Start

### Prerequisites

- Python 3.11+
- Git
- (Optional) OR-Tools for optimization: `pip install ortools`

### Installation

```bash
# Clone the factory
git clone <repo-url> ai-factory
cd ai-factory

# Set environment
export FACTORY_ROOT=$(pwd)
export FACTORY_DATA_ROOT=/data/factory  # Or any path

# Create data directories
mkdir -p $FACTORY_DATA_ROOT/{runs,datasets,models,cache}
```

### Run Your First Job

```bash
# Execute the bootstrap task
python -m ops.runner run tasks/001-bootstrap-context-bench.yaml

# Check what was created
ls $FACTORY_DATA_ROOT/runs/
```

### Inspect a Run

```bash
# List all runs
python -m ops.runner list

# View specific run manifest
cat ops/traces/<run_id>.manifest.yaml
```

## Directory Structure

```
ai-factory/
├── README.md                 # This file
├── specs/                    # WHAT to build (machine-readable)
│   └── context-bench.yaml    # Benchmark suite specification
├── tasks/                    # Work orders
│   └── 001-bootstrap-context-bench.yaml
├── ops/
│   ├── runner.py            # Job execution engine
│   ├── procedures/          # HOW to build (Python scripts)
│   │   └── bootstrap_context_bench.py
│   ├── eval/                # Evaluation suite definitions
│   │   └── context-bench-suite.yaml
│   ├── promotion/           # Promotion rules
│   │   └── context-bench-rules.yaml
│   ├── traces/              # Run manifests (pointers to payloads)
│   ├── schemas/             # Pydantic models + JSON schemas
│   ├── solvers/             # Neuro-symbolic reasoning tools
│   ├── gates/               # Quality enforcement gates
│   └── protocols/           # Reasoning protocol cards
├── docs/
│   ├── decisions/           # Architecture Decision Records
│   ├── runbooks/            # Operational guides
│   └── kb/                  # Knowledge base articles
├── repos/                   # Git worktrees for artifact repos
└── artifacts/               # Metadata pointers (no blobs)
```

## Core Concepts

### Specs (`specs/`)

Specifications define WHAT to build. They are machine-readable YAML files:

```yaml
# specs/context-bench.yaml
metadata:
  name: context-bench
  version: 1.0.0

interface:
  cli:
    - "harness run --model <model> --suite <suite>"
  outputs:
    - metrics.json

quality_contract:
  tests_pass: true
  deterministic: true
```

### Tasks (`tasks/`)

Work orders that reference specs and procedures:

```yaml
# tasks/001-bootstrap-context-bench.yaml
metadata:
  name: bootstrap-context-bench
  version: "0.1.0"

job:
  spec: specs/context-bench.yaml
  procedure: ops/procedures/bootstrap_context_bench.py
  inputs:
    spec_path: specs/context-bench.yaml
```

### Procedures (`ops/procedures/`)

Python scripts that implement the build logic:

```python
# ops/procedures/bootstrap_context_bench.py
def run(inputs: dict, outputs_dir: Path) -> dict:
    """Execute the procedure."""
    # Create artifact structure
    # Write source files
    # Return metrics
    return {"files_created": 15, "tests_pass": True}
```

### Gates (`ops/gates/`)

Quality enforcement functions that return pass/fail:

```python
from ops.schemas import GateResult

def validate_plan_gate(plan, initial_state, ...) -> GateResult:
    """Validate a plan by step-by-step simulation."""
    # Returns GateResult(name="validate_plan", status="pass"|"fail")
```

### Run Manifests (`ops/traces/`)

Pointers from Git to payload evidence:

```yaml
run_id: 20251225T070910Z_bootstrap-context-bench_75cf5d76
manifest_version: "0.1.1"
status: success
gates:
  - name: structure_valid
    status: pass
  - name: tests_pass
    status: pass
promotion:
  eligible: true
payload:
  uri: file:///data/factory/runs/20251225T070910Z.../
```

## Invariants

These guarantees are maintained across all factory operations:

1. **Everything provable**: Tests + benchmarks + traces + reproducible metadata
2. **Git = control plane**: Specs/docs/pointers in Git; payloads in /data
3. **No promotion without gates**: You ship passed thresholds, not vibes
4. **Every run yields trace**: No trace = can't improve systematically
5. **Stable interfaces**: Swap backends without rewriting workflows

## API Reference

### Runner (`ops/runner.py`)

```python
from ops.runner import FactoryRunner

runner = FactoryRunner(
    workspace=Path("/path/to/ai-factory"),
    data_root=Path("/data/factory"),
)

# Execute a job
trace = runner.run_job(Path("tasks/001-bootstrap.yaml"))

# Access results
print(trace.run_id)        # "20251225T070910Z_..."
print(trace.gates)         # [GateResult(...), ...]
print(trace.payload_path)  # Path to outputs
```

### State-Space Solver (`ops/solvers/state_space.py`)

For deterministic planning problems (e.g., elevator puzzle):

```python
from ops.solvers import StateSpaceSolver, StateSpaceProblem, Action

# Define the problem
problem = StateSpaceProblem(
    initial_state={"floor": 5},
    goal_test=lambda s: s["floor"] == 35,
    actions=[
        Action("up_7", lambda s: {"floor": s["floor"] + 7}),
        Action("down_11", lambda s: {"floor": s["floor"] - 11}),
    ],
    state_valid=lambda s: 0 <= s["floor"] <= 50,
)

# Solve
solver = StateSpaceSolver(algorithm="bfs")
result = solver.solve(problem)

print(result.success)      # True
print(result.plan)         # ["up_7", "up_7", ...]
print(result.plan_cost)    # 12.0
```

#### Convenience Function

```python
from ops.solvers.state_space import solve_elevator_puzzle

result = solve_elevator_puzzle(
    start=5,
    target=35,
    up_amount=7,
    down_amount=11,
    floor_min=0,
    floor_max=50,
)
```

### CP-SAT Solver (`ops/solvers/cpsat_wrapper.py`)

For optimization problems (requires `ortools`):

```python
from ops.solvers import CPSatSolver, CPSatProblem

problem = CPSatProblem(
    variables={
        "n_up": (0, 20),
        "n_down": (0, 20),
    },
    constraints=[
        "5 + 7*n_up - 11*n_down == 35",
    ],
    objective="minimize: n_up + n_down",
)

solver = CPSatSolver(time_limit_seconds=60)
result = solver.solve(problem)

print(result.status)           # "optimal"
print(result.solution)         # {"n_up": 9, "n_down": 3}
print(result.objective_value)  # 12.0
```

### Plan Validator (`ops/gates/validate_plan.py`)

Step-by-step plan simulation:

```python
from ops.gates import validate_elevator_plan

result = validate_elevator_plan(
    plan=["up_7", "up_7", "up_7", "down_11", ...],
    start=5,
    target=35,
)

print(result.valid)        # True
print(result.goal_reached) # True
print(result.final_state)  # {"floor": 35}

# Convert to factory gate format
gate_result = result.to_gate_result()
print(gate_result.status)  # "pass"
```

### Run Manifest Schema (`ops/schemas/run_manifest.py`)

```python
from ops.schemas import RunManifest, GateResult, PromotionState

manifest = RunManifest(
    manifest_version="0.1.1",
    run_id="20251225T...",
    created_at=datetime.now(),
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
)

# Check if promotable
print(manifest.is_promotable())  # True
print(manifest.gate_summary())   # {"pass": 2, "fail": 0, ...}
```

## Tool Schemas for LLM Function Calling

The factory provides JSON schemas compatible with OpenAI, MiniMax, and GLM:

```python
from ops.solvers import SOLVER_TOOLS, get_tool_schema, validate_tool_call

# Get all tool definitions
print(SOLVER_TOOLS)

# Get specific tool
schema = get_tool_schema("run_state_space_solver")

# Validate a tool call
result = validate_tool_call("run_state_space_solver", {
    "initial_state": {"floor": 5},
    "goal_condition": "state['floor'] == 35",
    ...
})
print(result)  # {"valid": True, "errors": []}
```

### Available Tools

| Tool | Purpose |
|------|---------|
| `extract_problem_spec` | NL → structured spec with decoy/goal separation |
| `run_state_space_solver` | BFS/Dijkstra for sequence planning |
| `run_cpsat_solver` | OR-Tools CP-SAT for optimization |
| `validate_plan` | Step-by-step plan simulation |
| `repair_spec` | Fix spec based on solver/validator errors |
| `back_translate_plan` | Plan → natural language explanation |

## Configuration

### Environment Variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `FACTORY_ROOT` | Workspace root | `/srv/factory-workspace` |
| `FACTORY_DATA_ROOT` | Payload storage | `/data/factory` |
| `FACTORY_REPLAY_MODE` | Cache behavior | `live` |
| `FACTORY_BACKEND` | Execution backend | `local` |

### CLI Flags

```bash
factory run --task <path> \
  --workspace <path> \
  --data-root <path> \
  --run-id <custom-id> \
  --backend local|docker \
  --replay live|replay|strict \
  --json
```

## Edge Cases

### Solver Cannot Find Solution

```python
result = solver.solve(problem)
if not result.success:
    print(result.failure_reason)
    # Common causes:
    # - Goal unreachable within bounds
    # - Decoy misclassified as required goal
    # - Missing action effects
```

### Gate Fails After Solver Succeeds

The solver finds a mathematically valid solution, but the validator rejects it:

```python
# This can happen when:
# 1. Solver model doesn't match validator model (different physics)
# 2. Intermediate states violate constraints not in solver
# 3. Off-by-one errors in bound checking

# Solution: Always run validator after solver
solver_result = solver.solve(problem)
validation = validator.validate(initial_state, solver_result.plan)
```

### Large State Spaces

```python
# Default limit is 100,000 expansions
solver = StateSpaceSolver(max_expansions=1000000)

# Or use CP-SAT for optimization (avoids enumeration)
```

### Missing OR-Tools

```python
from ops.solvers import CPSatSolver

solver = CPSatSolver()
result = solver.solve(problem)

if result.status == "error":
    print(result.failure_reason)
    # "ortools not installed. Run: pip install ortools"
```

## Scaling Path

| Stage | Description | Changes |
|-------|-------------|---------|
| 1 | Single machine | Local runner, local storage |
| 2 | Multi-GPU | Add Ray single-node |
| 3 | Multi-node | ZimaBoard head + GPU workers |
| 4 | Hybrid | Burst to cloud compute |

The job interface stays stable across all stages.

## Architecture Decisions

See `docs/decisions/` for full ADRs:

| ADR | Decision |
|-----|----------|
| [ADR-001](docs/decisions/ADR-001-git-as-control-plane.md) | Git as control plane, payloads outside |
| [ADR-002](docs/decisions/ADR-002-pr-based-promotion.md) | PR-based promotion (even solo) |
| [ADR-003](docs/decisions/ADR-003-spec-driven-artifacts.md) | Spec-driven artifact definitions |
| [ADR-004](docs/decisions/ADR-004-docker-sandbox.md) | Docker sandbox for execution |
| [ADR-005](docs/decisions/ADR-005-ray-deferred.md) | Ray deferred until needed |
| [ADR-006](docs/decisions/ADR-006-neuro-symbolic-solvers.md) | Neuro-symbolic solver integration |

## Protocol Cards

Reasoning protocols guide LLM behavior in a tool-backed way:

```yaml
# ops/protocols/reasoning/solver_backed.v0.1.3.yaml
protocol_id: solver_backed
version: "0.1.3"

instruction_block: |
  You are a COMPILER, not a reasoner.
  Translate NL → structured spec.
  External solvers do the reasoning.

  MUST separate:
  - hard_constraints (invariants)
  - required_goals (solver fails if unreachable)
  - optional_objectives (DECOYS - solver ignores)
```

## First Artifact: context-bench

The benchmark suite is the flagship artifact demonstrating the factory:

```
specs/context-bench.yaml           # What to build
tasks/001-bootstrap-context-bench  # Work order
ops/procedures/bootstrap_*         # How to build
ops/eval/context-bench-suite.yaml  # Quality criteria
ops/promotion/context-bench-rules  # Promotion gates
```

Run result: `ops/traces/20251225T070910Z_bootstrap-context-bench_75cf5d76.manifest.yaml`

## Contributing

1. Create spec in `specs/`
2. Create procedure in `ops/procedures/`
3. Create task in `tasks/`
4. Run and verify gates pass
5. PR with manifest trace

## License

MIT
