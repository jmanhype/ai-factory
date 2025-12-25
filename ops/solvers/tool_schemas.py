"""
Tool Schemas for LLM Function Calling

JSON schemas compatible with OpenAI, MiniMax, and GLM function calling.
The LLM can call these tools to invoke solvers and validators.

Oxford Pattern:
1. LLM calls extract_problem_spec() to structure NL into spec
2. LLM calls run_solver() with the spec
3. LLM calls validate_plan() to verify the solution
4. If validation fails, LLM calls repair_spec() and loops
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


# Tool definitions in OpenAI/MiniMax/GLM compatible format
SOLVER_TOOLS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "extract_problem_spec",
            "description": (
                "Extract a structured problem specification from natural language. "
                "MUST separate hard_constraints (must hold), required_goals (must achieve), "
                "and optional_objectives (nice-to-have/decoys that solver should ignore)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "problem_type": {
                        "type": "string",
                        "enum": ["state_space", "cpsat", "pddl"],
                        "description": "Type of problem formulation",
                    },
                    "description": {
                        "type": "string",
                        "description": "Human-readable problem description",
                    },
                    "hard_constraints": {
                        "type": "object",
                        "description": "Constraints that MUST hold (bounds, invariants)",
                        "additionalProperties": True,
                    },
                    "required_goals": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Goals that MUST be achieved (solver fails if unreachable)",
                    },
                    "optional_objectives": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Nice-to-have objectives / DECOYS (solver ignores these)",
                    },
                    "initial_state": {
                        "type": "object",
                        "description": "Starting state for state-space search",
                        "additionalProperties": True,
                    },
                    "actions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "effect": {"type": "string"},
                                "cost": {"type": "number", "default": 1},
                            },
                            "required": ["name", "effect"],
                        },
                        "description": "Available actions for state-space search",
                    },
                    "variables": {
                        "type": "object",
                        "description": "Variables for CP-SAT (name -> [min, max])",
                        "additionalProperties": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "minItems": 2,
                            "maxItems": 2,
                        },
                    },
                    "constraints": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Constraint expressions for CP-SAT",
                    },
                    "objective": {
                        "type": "string",
                        "description": "Optimization objective: 'minimize: expr' or 'maximize: expr'",
                    },
                },
                "required": ["problem_type", "hard_constraints", "required_goals"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_state_space_solver",
            "description": (
                "Run BFS/Dijkstra state-space search to find optimal plan. "
                "Returns success/failure, plan sequence, and cost."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "initial_state": {
                        "type": "object",
                        "description": "Starting state (e.g., {'floor': 5})",
                        "additionalProperties": True,
                    },
                    "goal_condition": {
                        "type": "string",
                        "description": "Goal as Python expression (e.g., 'state[\"floor\"] == 35')",
                    },
                    "actions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "effect": {"type": "string"},
                                "cost": {"type": "number", "default": 1},
                            },
                            "required": ["name", "effect"],
                        },
                    },
                    "state_valid": {
                        "type": "string",
                        "description": "Validity check as Python expression (e.g., '0 <= state[\"floor\"] <= 50')",
                    },
                    "algorithm": {
                        "type": "string",
                        "enum": ["bfs", "dijkstra"],
                        "default": "bfs",
                    },
                    "max_expansions": {
                        "type": "integer",
                        "default": 100000,
                    },
                },
                "required": ["initial_state", "goal_condition", "actions"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_cpsat_solver",
            "description": (
                "Run OR-Tools CP-SAT constraint solver for optimization problems. "
                "Returns optimal variable assignment and objective value."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "variables": {
                        "type": "object",
                        "description": "Variable bounds (name -> [min, max])",
                        "additionalProperties": {
                            "type": "array",
                            "items": {"type": "integer"},
                        },
                    },
                    "constraints": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Constraint expressions (e.g., '5 + 7*n_up - 11*n_down == 35')",
                    },
                    "objective": {
                        "type": "string",
                        "description": "Optimization: 'minimize: expr' or 'maximize: expr'",
                    },
                    "time_limit_seconds": {
                        "type": "number",
                        "default": 60,
                    },
                },
                "required": ["variables", "constraints"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "validate_plan",
            "description": (
                "Validate a plan by simulating it step-by-step. "
                "Checks that all actions are valid and goal is reached."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "initial_state": {
                        "type": "object",
                        "description": "Starting state",
                        "additionalProperties": True,
                    },
                    "plan": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Sequence of action names",
                    },
                    "actions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "effect": {"type": "string"},
                            },
                        },
                    },
                    "goal_condition": {
                        "type": "string",
                        "description": "Goal as Python expression",
                    },
                    "state_valid": {
                        "type": "string",
                        "description": "Validity check as Python expression",
                    },
                },
                "required": ["initial_state", "plan", "actions", "goal_condition"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "repair_spec",
            "description": (
                "Given solver/validator error logs, suggest repairs to the problem spec. "
                "Common repairs: reclassify decoy as optional, fix bounds, add missing constraint."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "original_spec": {
                        "type": "object",
                        "description": "The problem spec that failed",
                        "additionalProperties": True,
                    },
                    "error_logs": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Error messages from solver/validator",
                    },
                    "repair_type": {
                        "type": "string",
                        "enum": [
                            "reclassify_goal_as_optional",
                            "fix_bounds",
                            "add_constraint",
                            "remove_constraint",
                            "fix_action_effect",
                        ],
                    },
                    "repair_details": {
                        "type": "object",
                        "description": "Specific repair to apply",
                        "additionalProperties": True,
                    },
                },
                "required": ["original_spec", "error_logs", "repair_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "back_translate_plan",
            "description": (
                "Convert a formal plan (action sequence) back to natural language explanation. "
                "Suitable for presenting to users."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "plan": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Sequence of action names",
                    },
                    "initial_state": {
                        "type": "object",
                        "description": "Starting state",
                        "additionalProperties": True,
                    },
                    "final_state": {
                        "type": "object",
                        "description": "Ending state after plan execution",
                        "additionalProperties": True,
                    },
                    "context": {
                        "type": "string",
                        "description": "Original problem context for natural phrasing",
                    },
                },
                "required": ["plan", "initial_state", "final_state"],
            },
        },
    },
]


def get_tool_schema(tool_name: str) -> Optional[Dict[str, Any]]:
    """Get schema for a specific tool by name."""
    for tool in SOLVER_TOOLS:
        if tool["function"]["name"] == tool_name:
            return tool
    return None


def validate_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate a tool call against its schema.

    Returns: {"valid": bool, "errors": List[str]}
    """
    schema = get_tool_schema(tool_name)
    if schema is None:
        return {"valid": False, "errors": [f"Unknown tool: {tool_name}"]}

    params = schema["function"]["parameters"]
    required = params.get("required", [])
    properties = params.get("properties", {})

    errors = []

    # Check required fields
    for field in required:
        if field not in arguments:
            errors.append(f"Missing required field: {field}")

    # Check types (basic validation)
    for field, value in arguments.items():
        if field in properties:
            expected_type = properties[field].get("type")
            if expected_type == "string" and not isinstance(value, str):
                errors.append(f"Field '{field}' should be string, got {type(value).__name__}")
            elif expected_type == "object" and not isinstance(value, dict):
                errors.append(f"Field '{field}' should be object, got {type(value).__name__}")
            elif expected_type == "array" and not isinstance(value, list):
                errors.append(f"Field '{field}' should be array, got {type(value).__name__}")
            elif expected_type == "integer" and not isinstance(value, int):
                errors.append(f"Field '{field}' should be integer, got {type(value).__name__}")
            elif expected_type == "number" and not isinstance(value, (int, float)):
                errors.append(f"Field '{field}' should be number, got {type(value).__name__}")

    return {"valid": len(errors) == 0, "errors": errors}


# Convenience: list all tool names
TOOL_NAMES = [tool["function"]["name"] for tool in SOLVER_TOOLS]
