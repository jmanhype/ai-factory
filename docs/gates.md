# Quality Gates

Gates enforce quality before promotion. No artifact ships without passing its defined gates.

## Philosophy

> **Ship passed thresholds, not vibes.**

Every factory run produces gate results:
```yaml
gates:
  - name: structure_valid
    status: pass
  - name: tests_pass
    status: pass
  - name: determinism_verified
    status: pass
promotion:
  eligible: true  # All gates passed
```

## Gate Statuses

| Status | Meaning |
|--------|---------|
| `pass` | Gate check succeeded |
| `fail` | Gate check failed |
| `skip` | Gate not applicable for this run |
| `error` | Gate crashed during execution |

## Built-in Gates

### structure_valid

Validates artifact structure matches specification:

```python
# Checks:
# - Required directories exist
# - Required files exist
# - File naming conventions
# - Package structure valid
```

### tests_pass

Runs test suite and requires all tests pass:

```python
# Executes: pytest tests/ -v
# Fails if: any test fails or errors
# Skips if: no tests/ directory
```

### determinism_verified

Verifies reproducibility by running twice:

```python
# Runs procedure twice with same inputs
# Compares outputs for equality
# Fails if: outputs differ
```

### validate_plan

Step-by-step plan simulation gate. See [Plan Validator](#plan-validator).

## GateResult Schema

```python
from ops.schemas import GateResult

result = GateResult(
    name="tests_pass",           # Gate identifier
    status="pass",               # pass|fail|skip|error
    duration_ms=1234,            # Execution time (optional)
    details={                    # Additional info (optional)
        "tests_run": 15,
        "tests_passed": 15,
    },
)
```

## Plan Validator

Simulates a plan step-by-step to verify correctness.

### Basic Usage

```python
from ops.gates import PlanValidator, ActionSpec

validator = PlanValidator(
    actions=[
        ActionSpec("up_7", lambda s: {"floor": s["floor"] + 7}),
        ActionSpec("down_11", lambda s: {"floor": s["floor"] - 11}),
    ],
    state_valid=lambda s: 0 <= s["floor"] <= 50,
    goal_test=lambda s: s["floor"] == 35,
)

result = validator.validate(
    initial_state={"floor": 5},
    plan=["up_7", "up_7", "up_7", "down_11", "up_7"],
)

print(result.valid)        # True/False
print(result.goal_reached) # True/False
print(result.final_state)  # {"floor": 35}
```

### ActionSpec Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `name` | `str` | Yes | Action identifier (must match plan entries) |
| `effect` | `Callable[[State], State]` | Yes | State transformation function |
| `precondition` | `Callable[[State], bool]` | No | When action can be applied |

### ValidationResult Fields

| Field | Type | Description |
|-------|------|-------------|
| `valid` | `bool` | All actions executed without errors |
| `goal_reached` | `bool` | Final state satisfies goal test |
| `steps` | `List[StepResult]` | Per-step execution results |
| `final_state` | `State \| None` | State after plan execution |
| `failure_step` | `int \| None` | Index where validation failed |
| `failure_reason` | `str \| None` | Why validation failed |

### StepResult Fields

| Field | Type | Description |
|-------|------|-------------|
| `step_index` | `int` | Position in plan (0-indexed) |
| `action_name` | `str` | Action that was executed |
| `state_before` | `State` | State before action |
| `state_after` | `State` | State after action |
| `valid` | `bool` | Whether step succeeded |
| `error` | `str \| None` | Error message if failed |

### Converting to GateResult

```python
result = validator.validate(initial_state, plan)
gate_result = result.to_gate_result(gate_name="validate_plan")

print(gate_result.status)  # "pass" or "fail"
print(gate_result.details) # {"steps_validated": 12, ...}
```

### Convenience Function

```python
from ops.gates import validate_elevator_plan

result = validate_elevator_plan(
    plan=["up_7", "up_7", "down_11"],
    start=5,
    target=35,
    up_amount=7,
    down_amount=11,
    floor_min=0,
    floor_max=50,
)
```

### Factory Gate Function

For integration with the runner:

```python
from ops.gates import validate_plan_gate

gate_result = validate_plan_gate(
    plan=["up_7", "up_7"],
    initial_state={"floor": 5},
    actions=[
        {"name": "up_7", "effect": "{'floor': state['floor'] + 7}"},
        {"name": "down_11", "effect": "{'floor': state['floor'] - 11}"},
    ],
    goal_condition="state['floor'] == 35",
    state_valid_condition="0 <= state['floor'] <= 50",
)
```

## Failure Modes

### Unknown Action

```python
plan = ["up_7", "teleport"]  # teleport not defined
result = validator.validate(initial_state, plan)
# result.failure_reason = "Unknown action: teleport"
# result.failure_step = 1
```

### Precondition Failed

```python
actions = [
    ActionSpec(
        "up_7",
        lambda s: {"floor": s["floor"] + 7},
        precondition=lambda s: s["floor"] < 40,  # Can't go up near top
    ),
]
# If at floor 42, up_7 precondition fails
# result.failure_reason = "Precondition failed for up_7 at step 3"
```

### Invalid State

```python
# state_valid = lambda s: 0 <= s["floor"] <= 50
plan = ["up_7"] * 10  # Would reach floor 75
# result.failure_reason = "Invalid state after up_7: {'floor': 75}"
```

### Goal Not Reached

```python
plan = ["up_7", "up_7"]  # Only reaches floor 19
result = validator.validate({"floor": 5}, plan)
# result.valid = True (all steps executed)
# result.goal_reached = False (floor != 35)
```

## Writing Custom Gates

```python
from ops.schemas import GateResult
from typing import Any, Dict

def my_custom_gate(artifacts: Dict[str, Any]) -> GateResult:
    """
    Custom gate that checks something specific.

    Args:
        artifacts: Dict of artifact paths and content

    Returns:
        GateResult with pass/fail status
    """
    try:
        # Perform check
        readme_exists = "README.md" in artifacts
        has_tests = any("test_" in f for f in artifacts)

        if readme_exists and has_tests:
            return GateResult(
                name="my_custom_gate",
                status="pass",
                details={"readme": True, "tests": True},
            )
        else:
            return GateResult(
                name="my_custom_gate",
                status="fail",
                details={
                    "readme": readme_exists,
                    "tests": has_tests,
                    "reason": "Missing README or tests",
                },
            )
    except Exception as e:
        return GateResult(
            name="my_custom_gate",
            status="error",
            details={"exception": str(e)},
        )
```

## Gate Configuration

Gates are defined per-artifact in promotion rules:

```yaml
# ops/promotion/context-bench-rules.yaml
gates:
  required:
    - structure_valid
    - tests_pass
    - determinism_verified
  optional:
    - lint_format
    - coverage_threshold

thresholds:
  coverage_threshold:
    minimum: 80
```

## Best Practices

1. **Always validate solver output** - Solvers can have model mismatches
2. **Use skip for N/A gates** - Don't fail when gate doesn't apply
3. **Include duration_ms** - Helps identify slow gates
4. **Add details for debugging** - Makes failures actionable
5. **Fail fast** - Stop on first failure, don't continue checking
