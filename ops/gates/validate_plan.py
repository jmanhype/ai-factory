"""
Plan Validation Gate

Simulates a plan step-by-step to verify:
1. All actions are valid in their respective states
2. State constraints hold after each step
3. Goal is reached at the end

This is the "VAL/uVAL" equivalent from the Oxford paper.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ops.schemas import GateResult


State = Dict[str, Any]


@dataclass
class StepResult:
    """Result of validating a single plan step."""
    step_index: int
    action_name: str
    state_before: State
    state_after: State
    valid: bool
    error: Optional[str] = None


@dataclass
class ValidationResult:
    """Full plan validation result."""
    valid: bool
    goal_reached: bool
    steps: List[StepResult] = field(default_factory=list)
    final_state: Optional[State] = None
    failure_step: Optional[int] = None
    failure_reason: Optional[str] = None

    def to_gate_result(self, gate_name: str = "validate_plan") -> GateResult:
        """Convert to factory GateResult format."""
        if self.valid and self.goal_reached:
            return GateResult(
                name=gate_name,
                status="pass",
                details={
                    "steps_validated": len(self.steps),
                    "final_state": self.final_state,
                },
            )
        elif not self.valid:
            return GateResult(
                name=gate_name,
                status="fail",
                details={
                    "failure_step": self.failure_step,
                    "failure_reason": self.failure_reason,
                    "steps_before_failure": self.failure_step,
                },
            )
        else:
            return GateResult(
                name=gate_name,
                status="fail",
                details={
                    "failure_reason": "Goal not reached after plan execution",
                    "final_state": self.final_state,
                },
            )


@dataclass
class ActionSpec:
    """Specification for an action."""
    name: str
    effect: Callable[[State], State]
    precondition: Optional[Callable[[State], bool]] = None


class PlanValidator:
    """
    Validates plans by step-by-step simulation.

    Usage:
        validator = PlanValidator(
            actions=[
                ActionSpec("up_7", lambda s: {"floor": s["floor"] + 7}),
                ActionSpec("down_11", lambda s: {"floor": s["floor"] - 11}),
            ],
            state_valid=lambda s: 0 <= s["floor"] <= 50,
            goal_test=lambda s: s["floor"] == 35,
        )
        result = validator.validate({"floor": 5}, ["up_7", "up_7", "up_7", "up_7", "down_11", "up_7"])
    """

    def __init__(
        self,
        actions: List[ActionSpec],
        state_valid: Optional[Callable[[State], bool]] = None,
        goal_test: Optional[Callable[[State], bool]] = None,
    ):
        self.actions = {a.name: a for a in actions}
        self.state_valid = state_valid
        self.goal_test = goal_test

    def validate(
        self,
        initial_state: State,
        plan: List[str],
    ) -> ValidationResult:
        """Validate a plan by simulating each step."""
        state = initial_state.copy()
        steps: List[StepResult] = []

        for i, action_name in enumerate(plan):
            # Check action exists
            if action_name not in self.actions:
                return ValidationResult(
                    valid=False,
                    goal_reached=False,
                    steps=steps,
                    failure_step=i,
                    failure_reason=f"Unknown action: {action_name}",
                )

            action = self.actions[action_name]

            # Check precondition
            if action.precondition and not action.precondition(state):
                return ValidationResult(
                    valid=False,
                    goal_reached=False,
                    steps=steps,
                    failure_step=i,
                    failure_reason=f"Precondition failed for {action_name} at step {i}",
                )

            # Apply action
            state_before = state.copy()
            state = action.effect(state.copy())

            # Check state validity
            if self.state_valid and not self.state_valid(state):
                return ValidationResult(
                    valid=False,
                    goal_reached=False,
                    steps=steps,
                    final_state=state,
                    failure_step=i,
                    failure_reason=f"Invalid state after {action_name}: {state}",
                )

            steps.append(StepResult(
                step_index=i,
                action_name=action_name,
                state_before=state_before,
                state_after=state.copy(),
                valid=True,
            ))

        # Check goal
        goal_reached = self.goal_test(state) if self.goal_test else True

        return ValidationResult(
            valid=True,
            goal_reached=goal_reached,
            steps=steps,
            final_state=state,
        )


def validate_plan_gate(
    plan: List[str],
    initial_state: State,
    actions: List[Dict[str, Any]],
    goal_condition: str,
    state_valid_condition: Optional[str] = None,
) -> GateResult:
    """
    Factory gate function for plan validation.

    Args:
        plan: Sequence of action names
        initial_state: Starting state
        actions: List of {"name": str, "effect": str} dicts
        goal_condition: Python expression for goal (uses 'state' variable)
        state_valid_condition: Python expression for validity (uses 'state' variable)

    Returns:
        GateResult with pass/fail status
    """
    # Build action specs from dicts
    action_specs = []
    for action_dict in actions:
        name = action_dict["name"]
        effect_expr = action_dict["effect"]

        # Create effect function from expression
        # Expression should be like: "{'floor': state['floor'] + 7}"
        def make_effect(expr: str):
            def effect(state: State) -> State:
                return eval(expr)  # Safe in factory context
            return effect

        action_specs.append(ActionSpec(
            name=name,
            effect=make_effect(effect_expr),
        ))

    # Build goal test
    def goal_test(state: State) -> bool:
        return eval(goal_condition)

    # Build state validity
    state_valid = None
    if state_valid_condition:
        def state_valid(state: State) -> bool:
            return eval(state_valid_condition)

    # Validate
    validator = PlanValidator(
        actions=action_specs,
        state_valid=state_valid,
        goal_test=goal_test,
    )

    result = validator.validate(initial_state, plan)
    return result.to_gate_result()


def validate_elevator_plan(
    plan: List[str],
    start: int = 5,
    target: int = 35,
    up_amount: int = 7,
    down_amount: int = 11,
    floor_min: int = 0,
    floor_max: int = 50,
) -> ValidationResult:
    """
    Convenience function to validate an elevator puzzle plan.

    Example:
        result = validate_elevator_plan(
            ["up_7", "up_7", "up_7", "up_7", "down_11", "up_7"],
            start=5, target=35, up_amount=7, down_amount=11
        )
        assert result.valid and result.goal_reached
        assert result.final_state["floor"] == 35
    """
    validator = PlanValidator(
        actions=[
            ActionSpec(
                f"up_{up_amount}",
                lambda s, u=up_amount: {"floor": s["floor"] + u},
            ),
            ActionSpec(
                f"down_{down_amount}",
                lambda s, d=down_amount: {"floor": s["floor"] - d},
            ),
        ],
        state_valid=lambda s: floor_min <= s["floor"] <= floor_max,
        goal_test=lambda s: s["floor"] == target,
    )

    return validator.validate({"floor": start}, plan)
