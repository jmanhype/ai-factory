# Neuro-Symbolic Solvers

Tool-backed reasoning for AI Factory. The LLM compiles natural language into formal specifications; external solvers do the actual reasoning.

## Philosophy

> **LLM as Compiler, Solver as Reasoner**

Traditional approach:
```
NL → LLM "thinks" → Claims answer → Hope it's right
```

Neuro-symbolic approach:
```
NL → LLM compiles spec → Solver proves/finds → Validator verifies → Guaranteed correct
```

## Available Solvers

| Solver | Use Case | Optimality | Dependencies |
|--------|----------|------------|--------------|
| `StateSpaceSolver` | Sequence planning | BFS = optimal for unit cost | None |
| `CPSatSolver` | Constraint optimization | Provably optimal | `ortools` |

## State-Space Solver

BFS/Dijkstra for deterministic state-space search. Best for:
- Puzzle solving (elevator, sliding tiles)
- Path planning
- Sequential decision problems

### Basic Usage

```python
from ops.solvers import StateSpaceSolver, StateSpaceProblem, Action

# Define problem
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
```

### StateSpaceProblem Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `initial_state` | `Dict[str, Any]` | Yes | Starting state |
| `goal_test` | `Callable[[State], bool]` | Yes | Returns True when goal reached |
| `actions` | `List[Action]` | Yes | Available actions |
| `state_valid` | `Callable[[State], bool]` | No | Hard constraint checker |
| `problem_id` | `str` | No | Identifier for tracing |
| `hard_constraints` | `Dict` | No | Documented constraints |
| `required_goals` | `List[str]` | No | Goals that MUST be achieved |
| `optional_objectives` | `List[str]` | No | Decoys (solver ignores) |

### Action Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `name` | `str` | Yes | Action identifier |
| `effect` | `Callable[[State], State]` | Yes | State transformation |
| `cost` | `float` | No | Action cost (default: 1.0) |
| `precondition` | `Callable[[State], bool]` | No | When action is applicable |

### StateSpaceSolver Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `algorithm` | `"bfs" \| "dijkstra"` | `"dijkstra"` | Search algorithm |
| `max_expansions` | `int` | `100000` | Expansion limit |
| `trace_search` | `bool` | `False` | Record search trace |

### SearchResult Fields

| Field | Type | Description |
|-------|------|-------------|
| `success` | `bool` | Whether goal was reached |
| `plan` | `List[str]` | Sequence of action names |
| `plan_cost` | `float` | Total cost of plan |
| `states_explored` | `int` | Number of states visited |
| `final_state` | `State` | State after plan execution |
| `failure_reason` | `str \| None` | Why search failed |
| `search_trace` | `List[Dict]` | Full search history (if enabled) |

### Convenience Functions

```python
from ops.solvers.state_space import solve_elevator_puzzle

result = solve_elevator_puzzle(
    start=5,           # Starting floor
    target=35,         # Goal floor
    up_amount=7,       # Floors per up press
    down_amount=11,    # Floors per down press
    floor_min=0,       # Minimum valid floor
    floor_max=50,      # Maximum valid floor
)
```

## CP-SAT Solver

OR-Tools Constraint Satisfaction solver for optimization problems. Best for:
- Minimization/maximization objectives
- Complex constraint systems
- Finding optimal assignments

### Basic Usage

```python
from ops.solvers import CPSatSolver, CPSatProblem

problem = CPSatProblem(
    variables={
        "n_up": (0, 20),      # Variable with bounds
        "n_down": (0, 20),
    },
    constraints=[
        "5 + 7*n_up - 11*n_down == 35",  # Linear constraint
    ],
    objective="minimize: n_up + n_down",  # Optimization goal
)

solver = CPSatSolver(time_limit_seconds=60)
result = solver.solve(problem)
```

### CPSatProblem Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `variables` | `Dict[str, Tuple[int, int]]` | Yes | Variable name → (min, max) |
| `constraints` | `List[str \| Dict]` | Yes | Constraint expressions |
| `objective` | `str` | No | `"minimize: expr"` or `"maximize: expr"` |
| `problem_id` | `str` | No | Identifier for tracing |
| `hard_constraints` | `Dict` | No | Documented constraints |
| `required_goals` | `List[str]` | No | Goals that MUST be achieved |
| `optional_objectives` | `List[str]` | No | Decoys (solver ignores) |

### Constraint Syntax

String constraints support operators: `==`, `<=`, `>=`, `<`, `>`, `!=`

```python
constraints = [
    "x + y == 10",           # Equality
    "2*x - 3*y <= 15",       # Inequality with coefficients
    "x >= 0",                # Lower bound
]
```

Dict constraints for programmatic construction:
```python
{
    "type": "linear",
    "coeffs": {"x": 2, "y": 3},
    "op": "<=",
    "rhs": 10
}
```

### CPSatResult Fields

| Field | Type | Description |
|-------|------|-------------|
| `status` | `str` | `"optimal"`, `"feasible"`, `"infeasible"`, `"unknown"`, `"error"` |
| `success` | `bool` | Whether solution found (`status` in `["optimal", "feasible"]`) |
| `solution` | `Dict[str, int]` | Variable assignments |
| `objective_value` | `float \| None` | Optimal objective value |
| `solve_time_ms` | `float` | Solver runtime |
| `failure_reason` | `str \| None` | Why solving failed |

### Installation

```bash
pip install ortools
```

Without OR-Tools, the solver returns an error result:
```python
result.status == "error"
result.failure_reason == "ortools not installed. Run: pip install ortools"
```

## Tool Schemas for LLM Integration

JSON schemas compatible with OpenAI, MiniMax, GLM, and Claude function calling:

```python
from ops.solvers import SOLVER_TOOLS, get_tool_schema, validate_tool_call

# Get all tool definitions (for API registration)
tools = SOLVER_TOOLS

# Get specific tool schema
schema = get_tool_schema("run_state_space_solver")

# Validate LLM's tool call before execution
validation = validate_tool_call("run_state_space_solver", {
    "initial_state": {"floor": 5},
    "goal_condition": "state['floor'] == 35",
    "actions": [...]
})
if not validation["valid"]:
    print(validation["errors"])
```

### Available Tools

| Tool | Purpose |
|------|---------|
| `extract_problem_spec` | Parse NL into structured spec with decoy separation |
| `run_state_space_solver` | Execute BFS/Dijkstra search |
| `run_cpsat_solver` | Execute CP-SAT optimization |
| `validate_plan` | Verify plan by simulation |
| `repair_spec` | Fix spec based on solver errors |
| `back_translate_plan` | Explain plan in natural language |

## The Decoy Problem

LLMs often treat irrelevant information as constraints, causing solver failures.

**Example**: "Press buttons to reach floor 35. Notice the yellow card on floor 22."

Bad spec (LLM includes decoy):
```yaml
required_goals:
  - reach_floor_35
  - visit_floor_22  # DECOY! Makes problem unsolvable
```

Good spec (explicit separation):
```yaml
required_goals:
  - reach_floor_35

optional_objectives:  # Solver ignores these
  - yellow_card_visible
```

The `extract_problem_spec` tool enforces this separation.

## Error Handling

### Goal Unreachable

```python
result = solver.solve(problem)
if not result.success:
    if "not reachable" in result.failure_reason:
        # Check if a decoy was misclassified as required
        # Or if bounds are too restrictive
```

### Timeout

```python
solver = CPSatSolver(time_limit_seconds=300)  # 5 minutes
result = solver.solve(large_problem)

if result.status == "unknown":
    # Solver didn't finish in time
    # Try: simplify problem, increase limit, or use heuristics
```

### Invalid State During Search

```python
# If state_valid returns False, that branch is pruned
problem = StateSpaceProblem(
    ...,
    state_valid=lambda s: 0 <= s["floor"] <= 50,
)
# Actions that would go below 0 or above 50 are ignored
```

## Performance Tips

1. **Use BFS for unit-cost problems** - Dijkstra overhead not needed
2. **Set appropriate max_expansions** - Prevent runaway searches
3. **Prefer CP-SAT for optimization** - Avoids exhaustive enumeration
4. **Validate after solving** - Catches model mismatches

## Integration with Factory Gates

```python
from ops.gates import validate_plan_gate

# After solver finds plan
result = solver.solve(problem)

# Validate with factory gate
gate_result = validate_plan_gate(
    plan=result.plan,
    initial_state=problem.initial_state,
    actions=[...],
    goal_condition="state['floor'] == 35",
)

if gate_result.status == "fail":
    # Plan doesn't actually work - solver model was wrong
    raise ValueError(gate_result.details["failure_reason"])
```
