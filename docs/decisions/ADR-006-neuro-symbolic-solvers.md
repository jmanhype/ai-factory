# ADR-006: Neuro-Symbolic Solver Integration

## Status
Accepted

## Context

Protocol cards (v0.1.2) provide prompt-based reasoning guidance, but the LLM can still:
- Claim to run an algorithm without actually doing so
- Misclassify decoys as hard goals
- Produce plans that fail validation

The Oxford paper "An End-to-end Planning Framework with Agentic LLMs and PDDL" demonstrates that LLMs should be **compilers**, not reasoners. The actual reasoning is delegated to formal solvers that can **prove** correctness.

## Decision

Add `ops/solvers/` with tool-backed reasoning:

1. **LLM as Compiler**: NL → structured spec (JSON with explicit hard_constraints, required_goals, optional_objectives)
2. **Solver as Reasoner**: External solver finds/proves solution
3. **Validator as Proof**: Step-by-step simulation verifies plan
4. **Gate Enforces**: Factory gate requires validation pass

### Solver Options

| Problem Type | Solver | Use Case |
|--------------|--------|----------|
| Deterministic planning | State-space BFS/Dijkstra | Elevator puzzle, logistics |
| Optimization | OR-Tools CP-SAT | Minimize cost, maximize reward |
| Classical planning | Fast Downward (future) | PDDL domains |
| SMT | Z3 (future) | Symbolic constraints |

### Key Rescue: Decoy Classification

The "yellow card" failure mode (LLM treats decoy as hard goal) is solved by:

```yaml
hard_constraints:
  floor_bounds: [0, 50]
  start: 5
  target: 35

required_goals:
  - reach_floor_35

optional_objectives:  # DECOYS GO HERE
  - yellow_card_visible  # Solver ignores this
```

If it's not in `required_goals`, the solver doesn't try to satisfy it.

## Consequences

### Positive
- LLM claims become verifiable (solver output = proof)
- Decoy/goal separation is explicit and auditable
- Protocol cards become tool-backed contracts
- Same pattern works for MiniMax, GLM, OpenAI (via function calling)

### Negative
- Additional complexity (solver integration)
- Requires solver-specific problem encoding
- Python dependency on OR-Tools for CP-SAT

### Neutral
- Protocol cards remain valid as prompts; solvers are optional enhancement
- Manifest extended with solver results in traces

## Implementation

```
ops/solvers/
├── __init__.py           # Package exports
├── state_space.py        # BFS/Dijkstra for state-space search
├── cpsat_wrapper.py      # OR-Tools CP-SAT integration
└── tool_schemas.py       # JSON schemas for LLM function calling

ops/gates/
├── __init__.py
└── validate_plan.py      # Step-by-step plan simulation
```

## References

- [Oxford Paper: LLM + PDDL Planning](https://arxiv.org/html/2512.09629v1)
- [Fast Downward Planning System](https://arxiv.org/abs/1109.6051)
- [OR-Tools CP-SAT](https://developers.google.com/optimization/cp/cp_solver)
