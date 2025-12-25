"""
OR-Tools CP-SAT Wrapper

Provides constraint satisfaction/optimization for problems where:
- Optimization is native (minimize/maximize)
- Bounds are cleanly enforced
- Decoys are naturally excluded from constraints

Example (elevator as optimization):
    problem = CPSatProblem(
        variables={"num_ups": (0, 10), "num_downs": (0, 10)},
        constraints=[
            "5 + 7*num_ups - 11*num_downs == 35",  # Reach floor 35
            "5 + 7*num_ups - 11*num_downs >= 0",   # Never below 0
            "5 + 7*num_ups - 11*num_downs <= 50",  # Never above 50
        ],
        objective="minimize: num_ups + num_downs",
    )
    result = CPSatSolver().solve(problem)
    # result.solution = {"num_ups": 4, "num_downs": 1}
    # result.objective_value = 5
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    from ortools.sat.python import cp_model
    HAS_ORTOOLS = True
except ImportError:
    HAS_ORTOOLS = False


@dataclass
class CPSatProblem:
    """
    Specification for a CP-SAT problem.

    LLM generates this from natural language.
    OR-Tools solves for optimal assignment.
    """
    # Variable definitions: name -> (lower_bound, upper_bound)
    variables: Dict[str, Tuple[int, int]]

    # Constraints as strings or structured dicts
    # String format: "expr op expr" where op is ==, <=, >=, <, >, !=
    constraints: List[Union[str, Dict[str, Any]]]

    # Objective: "minimize: expr" or "maximize: expr" or None (satisfaction only)
    objective: Optional[str] = None

    # Metadata
    problem_id: str = "unnamed"
    description: str = ""

    # Oxford pattern: explicit goal/decoy separation
    hard_constraints: Optional[Dict[str, Any]] = None
    required_goals: Optional[List[str]] = None
    optional_objectives: Optional[List[str]] = None


@dataclass
class CPSatResult:
    """Result of CP-SAT solving."""
    status: str  # "optimal", "feasible", "infeasible", "unknown", "error"
    solution: Dict[str, int] = field(default_factory=dict)
    objective_value: Optional[float] = None
    solve_time_ms: float = 0.0

    # For debugging/repair
    failure_reason: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.status in ("optimal", "feasible")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            "status": self.status,
            "success": self.success,
            "solution": self.solution,
            "objective_value": self.objective_value,
            "solve_time_ms": self.solve_time_ms,
            "failure_reason": self.failure_reason,
        }


class CPSatSolver:
    """
    Wrapper around OR-Tools CP-SAT solver.

    Usage:
        solver = CPSatSolver(time_limit_seconds=60)
        result = solver.solve(problem)
    """

    def __init__(self, time_limit_seconds: float = 60.0):
        self.time_limit_seconds = time_limit_seconds

    def solve(self, problem: CPSatProblem) -> CPSatResult:
        """Solve the CP-SAT problem."""
        if not HAS_ORTOOLS:
            return CPSatResult(
                status="error",
                failure_reason="ortools not installed. Run: pip install ortools",
            )

        try:
            return self._solve_internal(problem)
        except Exception as e:
            return CPSatResult(
                status="error",
                failure_reason=f"Solver exception: {e}",
            )

    def _solve_internal(self, problem: CPSatProblem) -> CPSatResult:
        """Internal solve with OR-Tools."""
        model = cp_model.CpModel()
        variables: Dict[str, Any] = {}

        # Create variables
        for name, (lb, ub) in problem.variables.items():
            variables[name] = model.NewIntVar(lb, ub, name)

        # Add constraints
        for constraint in problem.constraints:
            if isinstance(constraint, str):
                self._add_string_constraint(model, variables, constraint)
            elif isinstance(constraint, dict):
                self._add_dict_constraint(model, variables, constraint)

        # Set objective if specified
        if problem.objective:
            self._set_objective(model, variables, problem.objective)

        # Solve
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit_seconds

        status = solver.Solve(model)

        # Map status
        status_map = {
            cp_model.OPTIMAL: "optimal",
            cp_model.FEASIBLE: "feasible",
            cp_model.INFEASIBLE: "infeasible",
            cp_model.MODEL_INVALID: "error",
            cp_model.UNKNOWN: "unknown",
        }
        status_str = status_map.get(status, "unknown")

        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            solution = {name: solver.Value(var) for name, var in variables.items()}
            obj_val = solver.ObjectiveValue() if problem.objective else None
            return CPSatResult(
                status=status_str,
                solution=solution,
                objective_value=obj_val,
                solve_time_ms=solver.WallTime() * 1000,
            )
        elif status == cp_model.INFEASIBLE:
            return CPSatResult(
                status="infeasible",
                failure_reason="No solution exists - constraints are unsatisfiable",
                solve_time_ms=solver.WallTime() * 1000,
            )
        else:
            return CPSatResult(
                status=status_str,
                failure_reason=f"Solver returned status: {status_str}",
                solve_time_ms=solver.WallTime() * 1000,
            )

    def _add_string_constraint(
        self,
        model: "cp_model.CpModel",
        variables: Dict[str, Any],
        constraint: str,
    ) -> None:
        """Parse and add a string constraint like '5 + 7*num_ups == 35'."""
        # Simple parser for linear constraints
        constraint = constraint.strip()

        # Find operator
        for op in ["==", "<=", ">=", "!=", "<", ">"]:
            if op in constraint:
                left, right = constraint.split(op, 1)
                left_expr = self._parse_expr(left.strip(), variables)
                right_expr = self._parse_expr(right.strip(), variables)

                if op == "==":
                    model.Add(left_expr == right_expr)
                elif op == "<=":
                    model.Add(left_expr <= right_expr)
                elif op == ">=":
                    model.Add(left_expr >= right_expr)
                elif op == "<":
                    model.Add(left_expr < right_expr)
                elif op == ">":
                    model.Add(left_expr > right_expr)
                elif op == "!=":
                    model.Add(left_expr != right_expr)
                return

        raise ValueError(f"Could not parse constraint: {constraint}")

    def _parse_expr(self, expr: str, variables: Dict[str, Any]) -> Any:
        """Parse a linear expression into OR-Tools format."""
        # Handle simple expressions: "5 + 7*num_ups - 11*num_downs"
        # This is a simplified parser; production would use proper parsing
        expr = expr.replace(" ", "")

        # Try as integer first
        try:
            return int(expr)
        except ValueError:
            pass

        # Try as variable
        if expr in variables:
            return variables[expr]

        # Handle compound expression
        # Split on + and - while keeping the operators
        import re
        terms = re.split(r'(?=[+-])', expr)
        terms = [t for t in terms if t]

        result = 0
        for term in terms:
            term = term.strip()
            if not term:
                continue

            # Parse coefficient * variable
            if '*' in term:
                parts = term.split('*')
                if len(parts) == 2:
                    coef_str, var_name = parts
                    coef = int(coef_str)
                    if var_name in variables:
                        result = result + coef * variables[var_name]
                    else:
                        raise ValueError(f"Unknown variable: {var_name}")
            elif term.lstrip('+-').isdigit():
                result = result + int(term)
            elif term.lstrip('+-') in variables:
                sign = -1 if term.startswith('-') else 1
                var_name = term.lstrip('+-')
                result = result + sign * variables[var_name]
            else:
                raise ValueError(f"Could not parse term: {term}")

        return result

    def _add_dict_constraint(
        self,
        model: "cp_model.CpModel",
        variables: Dict[str, Any],
        constraint: Dict[str, Any],
    ) -> None:
        """Add a structured constraint dict."""
        # Format: {"type": "linear", "coeffs": {"x": 2, "y": 3}, "op": "<=", "rhs": 10}
        ctype = constraint.get("type", "linear")

        if ctype == "linear":
            coeffs = constraint.get("coeffs", {})
            op = constraint.get("op", "==")
            rhs = constraint.get("rhs", 0)

            expr = sum(coef * variables[var] for var, coef in coeffs.items())

            if op == "==":
                model.Add(expr == rhs)
            elif op == "<=":
                model.Add(expr <= rhs)
            elif op == ">=":
                model.Add(expr >= rhs)

    def _set_objective(
        self,
        model: "cp_model.CpModel",
        variables: Dict[str, Any],
        objective: str,
    ) -> None:
        """Set the optimization objective."""
        objective = objective.strip()

        if objective.startswith("minimize:"):
            expr_str = objective[9:].strip()
            expr = self._parse_expr(expr_str, variables)
            model.Minimize(expr)
        elif objective.startswith("maximize:"):
            expr_str = objective[9:].strip()
            expr = self._parse_expr(expr_str, variables)
            model.Maximize(expr)


def solve_elevator_cpsat(
    start: int,
    target: int,
    up_amount: int,
    down_amount: int,
    floor_min: int = 0,
    floor_max: int = 50,
    max_presses: int = 20,
) -> CPSatResult:
    """
    Solve elevator puzzle using CP-SAT optimization.

    Returns optimal number of button presses.

    Note: This finds the optimal counts but not the sequence.
    For sequence, use state_space solver.
    """
    # The floor after n_up ups and n_down downs:
    # floor = start + up_amount * n_up - down_amount * n_down

    problem = CPSatProblem(
        problem_id="elevator_cpsat",
        description=f"Start {start}, target {target}, +{up_amount}/-{down_amount}",
        variables={
            "n_up": (0, max_presses),
            "n_down": (0, max_presses),
        },
        constraints=[
            f"{start} + {up_amount}*n_up - {down_amount}*n_down == {target}",
        ],
        objective="minimize: n_up + n_down",
        hard_constraints={
            "floor_bounds": [floor_min, floor_max],
            "start": start,
            "target": target,
        },
        required_goals=["reach_target_floor"],
        optional_objectives=[],
    )

    solver = CPSatSolver()
    return solver.solve(problem)
