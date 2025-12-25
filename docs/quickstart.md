# Quickstart Guide

Get your first AI Factory artifact manufactured in 10 minutes.

## Prerequisites

- Python 3.11+
- Git
- ~500MB disk space for data

## Step 1: Clone and Setup

```bash
# Clone the factory
git clone <repo-url> ai-factory
cd ai-factory

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
pip install pydantic pyyaml

# Optional: for optimization solver
pip install ortools
```

## Step 2: Configure Environment

```bash
# Set factory workspace (current directory)
export FACTORY_ROOT=$(pwd)

# Set data storage location
export FACTORY_DATA_ROOT=/data/factory  # Linux
# export FACTORY_DATA_ROOT=$HOME/factory-data  # macOS alternative

# Create data directories
mkdir -p $FACTORY_DATA_ROOT/{runs,datasets,models,cache}
```

## Step 3: Run Your First Job

```bash
# Execute the bootstrap task
python -m ops.runner run tasks/001-bootstrap-context-bench.yaml
```

Expected output:
```
[2025-12-25T07:09:10] Starting job: bootstrap-context-bench
[2025-12-25T07:09:10] Executing procedure: bootstrap_context_bench
[2025-12-25T07:09:12] Running gates...
[2025-12-25T07:09:12]   ✅ structure_valid: pass
[2025-12-25T07:09:14]   ✅ tests_pass: pass
[2025-12-25T07:09:15]   ✅ determinism_verified: pass
[2025-12-25T07:09:15] Run complete: 20251225T070910Z_bootstrap-context-bench_75cf5d76
[2025-12-25T07:09:15] Promotion eligible: True
```

## Step 4: Explore the Results

### View the manifest

```bash
cat ops/traces/20251225T*.manifest.yaml
```

```yaml
run_id: 20251225T070910Z_bootstrap-context-bench_75cf5d76
manifest_version: "0.1.1"
status: success
gates:
  - name: structure_valid
    status: pass
  - name: tests_pass
    status: pass
  - name: determinism_verified
    status: pass
promotion:
  eligible: true
  merged: false
payload:
  uri: file:///data/factory/runs/20251225T070910Z.../
```

### View the generated artifact

```bash
ls $FACTORY_DATA_ROOT/runs/20251225T*/outputs/context-bench/
```

```
README.md
CHANGELOG.md
pyproject.toml
harness/
  __init__.py
  cli.py
  runner.py
  suite.py
  results.py
tests/
  test_runner.py
  test_suite.py
  test_determinism.py
docs/
  methodology.md
```

### Run the artifact's tests

```bash
cd $FACTORY_DATA_ROOT/runs/20251225T*/outputs/context-bench/
pip install -e ".[dev]"
pytest tests/ -v
```

## Step 5: Use the Solvers

### Solve an elevator puzzle

```python
from ops.solvers import solve_elevator_puzzle

# Start at floor 5, target floor 35
# Buttons: +7 and -11
# Building: floors 0-50
result = solve_elevator_puzzle(
    start=5,
    target=35,
    up_amount=7,
    down_amount=11,
)

print(f"Solution: {result.plan}")
print(f"Steps: {len(result.plan)}")
# Solution: ['up_7', 'up_7', 'up_7', ...]
# Steps: 12
```

### Validate a plan

```python
from ops.gates import validate_elevator_plan

result = validate_elevator_plan(
    plan=['up_7', 'up_7', 'up_7', 'up_7', 'up_7', 'up_7',
          'down_11', 'up_7', 'up_7', 'down_11', 'up_7', 'down_11'],
    start=5,
    target=35,
)

print(f"Valid: {result.valid}")
print(f"Goal reached: {result.goal_reached}")
print(f"Final floor: {result.final_state['floor']}")
```

## Step 6: Create Your Own Artifact

### 1. Create a spec

```yaml
# specs/my-tool.yaml
metadata:
  name: my-tool
  version: 1.0.0
  description: My custom tool

interface:
  cli:
    - "my-tool --help"
  python:
    - "from my_tool import run"

quality_contract:
  tests_pass: true
  has_readme: true
```

### 2. Create a procedure

```python
# ops/procedures/bootstrap_my_tool.py
from pathlib import Path

def run(inputs: dict, outputs_dir: Path) -> dict:
    """Bootstrap my-tool artifact."""
    tool_dir = outputs_dir / "my-tool"
    tool_dir.mkdir(parents=True, exist_ok=True)

    # Create README
    (tool_dir / "README.md").write_text("# My Tool\n\nDescription here.")

    # Create source
    src_dir = tool_dir / "my_tool"
    src_dir.mkdir()
    (src_dir / "__init__.py").write_text('def run(): print("Hello!")')

    # Create tests
    tests_dir = tool_dir / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_basic.py").write_text('''
def test_import():
    from my_tool import run
    assert callable(run)
''')

    return {"files_created": 4}
```

### 3. Create a task

```yaml
# tasks/002-bootstrap-my-tool.yaml
metadata:
  name: bootstrap-my-tool
  version: "0.1.0"

job:
  spec: specs/my-tool.yaml
  procedure: ops/procedures/bootstrap_my_tool.py
  inputs:
    spec_path: specs/my-tool.yaml
```

### 4. Run it

```bash
python -m ops.runner run tasks/002-bootstrap-my-tool.yaml
```

## Common Commands

```bash
# Run a job
python -m ops.runner run tasks/<task>.yaml

# List all runs
python -m ops.runner list

# Validate manifests
python -m ops.schemas.validate_manifest --all

# Test solvers
python -c "from ops.solvers import solve_elevator_puzzle; print(solve_elevator_puzzle(5, 35, 7, 11))"
```

## Project Structure After Setup

```
ai-factory/
├── specs/                    # What to build
│   ├── context-bench.yaml
│   └── my-tool.yaml
├── tasks/                    # Work orders
│   ├── 001-bootstrap-context-bench.yaml
│   └── 002-bootstrap-my-tool.yaml
├── ops/
│   ├── procedures/           # How to build
│   │   ├── bootstrap_context_bench.py
│   │   └── bootstrap_my_tool.py
│   ├── traces/               # Run manifests
│   ├── solvers/              # Reasoning tools
│   └── gates/                # Quality checks
└── docs/                     # Documentation

/data/factory/               # Outside Git
├── runs/                    # Job outputs
│   └── 20251225T.../
│       └── outputs/
│           └── context-bench/
└── cache/                   # LLM cache
```

## Next Steps

1. Read [Architecture Decisions](decisions/) to understand design choices
2. Explore [Solvers](solvers.md) for tool-backed reasoning
3. Learn about [Gates](gates.md) for quality enforcement
4. Check [Schemas](schemas.md) for manifest structure

## Troubleshooting

### "ModuleNotFoundError: No module named 'ops'"

Make sure you're in the ai-factory directory and have set PYTHONPATH:
```bash
cd /path/to/ai-factory
export PYTHONPATH=$(pwd):$PYTHONPATH
```

### "FileNotFoundError: data_root"

Set the environment variable:
```bash
export FACTORY_DATA_ROOT=/data/factory
mkdir -p $FACTORY_DATA_ROOT/{runs,datasets,models,cache}
```

### "ortools not installed"

CP-SAT solver requires OR-Tools:
```bash
pip install ortools
```

### Tests fail in generated artifact

Check the test output carefully. Common issues:
- Missing dependencies in pyproject.toml
- Import path errors
- Test fixtures not set up
