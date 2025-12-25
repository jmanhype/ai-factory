"""
AI Factory Solver Integrations

Provides tool-backed reasoning for neuro-symbolic planning.
LLM compiles specs → Solver reasons → Validator proves → Gate enforces.

Solvers:
- state_space: BFS/Dijkstra for deterministic state-space search
- cpsat: OR-Tools CP-SAT for constraint satisfaction/optimization
- pddl: PDDL compilation + Fast Downward integration (future)

Tool Schemas:
- JSON schemas for LLM function calling (MiniMax, GLM, OpenAI compatible)
"""

from ops.solvers.state_space import (
    StateSpaceProblem,
    StateSpaceSolver,
    SearchResult,
)
from ops.solvers.cpsat_wrapper import (
    CPSatProblem,
    CPSatSolver,
    CPSatResult,
)
from ops.solvers.tool_schemas import (
    SOLVER_TOOLS,
    get_tool_schema,
    validate_tool_call,
)

__all__ = [
    # State-space search
    "StateSpaceProblem",
    "StateSpaceSolver",
    "SearchResult",
    # CP-SAT
    "CPSatProblem",
    "CPSatSolver",
    "CPSatResult",
    # Tool schemas
    "SOLVER_TOOLS",
    "get_tool_schema",
    "validate_tool_call",
]
