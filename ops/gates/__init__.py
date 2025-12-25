"""
AI Factory Gates

Evaluation gates that enforce quality/correctness before promotion.
Gates return GateResult with pass/fail/skip/error status.

Gates:
- validate_plan: Simulates plan step-by-step, verifies goal reached
- structure_valid: Checks manifest/artifact structure
- tests_pass: Runs test suite
- determinism_verified: Compares multiple runs for consistency
"""

from ops.gates.validate_plan import (
    PlanValidator,
    ValidationResult,
    validate_plan_gate,
)

__all__ = [
    "PlanValidator",
    "ValidationResult",
    "validate_plan_gate",
]
