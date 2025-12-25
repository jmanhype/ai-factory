"""
State-Space Search Solver

Provides BFS/Dijkstra for deterministic state-space problems.
The LLM compiles NL → StateSpaceProblem spec, solver finds optimal path.

Example (elevator puzzle):
    problem = StateSpaceProblem(
        initial_state={"floor": 5},
        goal_test=lambda s: s["floor"] == 35,
        actions=[
            Action("up_7", lambda s: {"floor": s["floor"] + 7}, cost=1),
            Action("down_11", lambda s: {"floor": s["floor"] - 11}, cost=1),
        ],
        state_valid=lambda s: 0 <= s["floor"] <= 50,
    )
    result = StateSpaceSolver().solve(problem)
    # result.plan = ["up_7", "up_7", "up_7", "up_7", "down_11", "up_7"]
"""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


State = Dict[str, Any]


@dataclass
class Action:
    """A named action with effect function and optional cost."""
    name: str
    effect: Callable[[State], State]
    cost: float = 1.0
    precondition: Optional[Callable[[State], bool]] = None

    def is_applicable(self, state: State) -> bool:
        """Check if action can be applied in given state."""
        if self.precondition is None:
            return True
        return self.precondition(state)

    def apply(self, state: State) -> State:
        """Apply action to state, returning new state."""
        return self.effect(state.copy())


@dataclass
class StateSpaceProblem:
    """
    Specification for a state-space search problem.

    LLM generates this from natural language.
    Solver finds optimal plan.
    """
    initial_state: State
    goal_test: Callable[[State], bool]
    actions: List[Action]
    state_valid: Optional[Callable[[State], bool]] = None

    # Metadata for tracing
    problem_id: str = "unnamed"
    description: str = ""

    # Explicit goal/decoy separation (from Oxford pattern)
    hard_constraints: Optional[Dict[str, Any]] = None
    required_goals: Optional[List[str]] = None
    optional_objectives: Optional[List[str]] = None  # Decoys go here

    def is_valid_state(self, state: State) -> bool:
        """Check if state satisfies hard constraints."""
        if self.state_valid is None:
            return True
        return self.state_valid(state)


@dataclass
class SearchResult:
    """Result of state-space search."""
    success: bool
    plan: List[str] = field(default_factory=list)
    plan_cost: float = 0.0
    states_explored: int = 0
    final_state: Optional[State] = None

    # For debugging/repair
    failure_reason: Optional[str] = None
    search_trace: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict for tracing."""
        return {
            "success": self.success,
            "plan": self.plan,
            "plan_cost": self.plan_cost,
            "states_explored": self.states_explored,
            "final_state": self.final_state,
            "failure_reason": self.failure_reason,
        }


def _state_key(state: State) -> str:
    """Convert state to hashable key for visited set."""
    return str(sorted(state.items()))


class StateSpaceSolver:
    """
    State-space search with BFS (unweighted) or Dijkstra (weighted).

    Usage:
        solver = StateSpaceSolver(algorithm="dijkstra", max_expansions=10000)
        result = solver.solve(problem)
    """

    def __init__(
        self,
        algorithm: str = "dijkstra",
        max_expansions: int = 100000,
        trace_search: bool = False,
    ):
        self.algorithm = algorithm
        self.max_expansions = max_expansions
        self.trace_search = trace_search

    def solve(self, problem: StateSpaceProblem) -> SearchResult:
        """Find optimal plan from initial state to goal."""
        if self.algorithm == "bfs":
            return self._bfs(problem)
        elif self.algorithm == "dijkstra":
            return self._dijkstra(problem)
        else:
            return SearchResult(
                success=False,
                failure_reason=f"Unknown algorithm: {self.algorithm}",
            )

    def _bfs(self, problem: StateSpaceProblem) -> SearchResult:
        """Breadth-first search (optimal for unit-cost actions)."""
        initial = problem.initial_state

        if problem.goal_test(initial):
            return SearchResult(
                success=True,
                plan=[],
                plan_cost=0.0,
                states_explored=1,
                final_state=initial,
            )

        # Queue: (state, plan_so_far)
        queue: deque = deque([(initial, [])])
        visited: Set[str] = {_state_key(initial)}
        expansions = 0
        trace = []

        while queue and expansions < self.max_expansions:
            state, plan = queue.popleft()
            expansions += 1

            if self.trace_search:
                trace.append({"state": state.copy(), "plan": plan.copy()})

            for action in problem.actions:
                if not action.is_applicable(state):
                    continue

                new_state = action.apply(state)

                if not problem.is_valid_state(new_state):
                    continue

                state_key = _state_key(new_state)
                if state_key in visited:
                    continue

                new_plan = plan + [action.name]

                if problem.goal_test(new_state):
                    return SearchResult(
                        success=True,
                        plan=new_plan,
                        plan_cost=float(len(new_plan)),
                        states_explored=expansions,
                        final_state=new_state,
                        search_trace=trace,
                    )

                visited.add(state_key)
                queue.append((new_state, new_plan))

        return SearchResult(
            success=False,
            states_explored=expansions,
            failure_reason="Goal not reachable within expansion limit",
            search_trace=trace,
        )

    def _dijkstra(self, problem: StateSpaceProblem) -> SearchResult:
        """Dijkstra's algorithm (optimal for weighted actions)."""
        initial = problem.initial_state

        if problem.goal_test(initial):
            return SearchResult(
                success=True,
                plan=[],
                plan_cost=0.0,
                states_explored=1,
                final_state=initial,
            )

        # Priority queue: (cost, counter, state, plan)
        counter = 0
        heap: List[Tuple[float, int, State, List[str]]] = [(0.0, counter, initial, [])]
        visited: Set[str] = set()
        expansions = 0
        trace = []

        while heap and expansions < self.max_expansions:
            cost, _, state, plan = heapq.heappop(heap)

            state_key = _state_key(state)
            if state_key in visited:
                continue
            visited.add(state_key)
            expansions += 1

            if self.trace_search:
                trace.append({"state": state.copy(), "plan": plan.copy(), "cost": cost})

            if problem.goal_test(state):
                return SearchResult(
                    success=True,
                    plan=plan,
                    plan_cost=cost,
                    states_explored=expansions,
                    final_state=state,
                    search_trace=trace,
                )

            for action in problem.actions:
                if not action.is_applicable(state):
                    continue

                new_state = action.apply(state)

                if not problem.is_valid_state(new_state):
                    continue

                new_key = _state_key(new_state)
                if new_key in visited:
                    continue

                new_cost = cost + action.cost
                new_plan = plan + [action.name]
                counter += 1
                heapq.heappush(heap, (new_cost, counter, new_state, new_plan))

        return SearchResult(
            success=False,
            states_explored=expansions,
            failure_reason="Goal not reachable within expansion limit",
            search_trace=trace,
        )


def solve_elevator_puzzle(
    start: int,
    target: int,
    up_amount: int,
    down_amount: int,
    floor_min: int = 0,
    floor_max: int = 50,
) -> SearchResult:
    """
    Convenience function for the classic elevator puzzle.

    Example:
        result = solve_elevator_puzzle(start=5, target=35, up_amount=7, down_amount=11)
        # result.plan = ["up_7", "up_7", "up_7", "up_7", "down_11", "up_7"]
        # result.plan_cost = 6.0
    """
    problem = StateSpaceProblem(
        problem_id="elevator_puzzle",
        description=f"Start {start}, target {target}, +{up_amount}/-{down_amount}, bounds [{floor_min}, {floor_max}]",
        initial_state={"floor": start},
        goal_test=lambda s: s["floor"] == target,
        actions=[
            Action(
                f"up_{up_amount}",
                lambda s, u=up_amount: {"floor": s["floor"] + u},
                cost=1.0,
            ),
            Action(
                f"down_{down_amount}",
                lambda s, d=down_amount: {"floor": s["floor"] - d},
                cost=1.0,
            ),
        ],
        state_valid=lambda s: floor_min <= s["floor"] <= floor_max,
        hard_constraints={
            "floor_bounds": [floor_min, floor_max],
            "start": start,
            "target": target,
        },
        required_goals=["reach_target_floor"],
        optional_objectives=[],  # No decoys
    )

    solver = StateSpaceSolver(algorithm="bfs")
    return solver.solve(problem)
