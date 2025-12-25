#!/usr/bin/env python3
"""
Manifest Validator

Validates run manifests against the JSON Schema.
Can be used as a gate or standalone tool.

Usage:
    python -m ops.schemas.validate_manifest <manifest.json>
    python -m ops.schemas.validate_manifest --all  # validate all manifests
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False

# Fallback to Pydantic validation if jsonschema not available
try:
    from ops.schemas.run_manifest import RunManifest
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False


SCHEMA_PATH = Path(__file__).parent / "run_manifest.schema.json"


def load_schema() -> dict:
    """Load the JSON Schema for run manifests."""
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema not found: {SCHEMA_PATH}")
    return json.loads(SCHEMA_PATH.read_text())


def validate_with_jsonschema(manifest: dict, schema: dict) -> Tuple[bool, List[str]]:
    """Validate manifest using jsonschema library."""
    if not HAS_JSONSCHEMA:
        return False, ["jsonschema library not installed"]

    validator = jsonschema.Draft202012Validator(schema)
    errors = list(validator.iter_errors(manifest))

    if errors:
        messages = []
        for error in errors:
            path = ".".join(str(p) for p in error.absolute_path) or "(root)"
            messages.append(f"{path}: {error.message}")
        return False, messages

    return True, []


def validate_with_pydantic(manifest: dict) -> Tuple[bool, List[str]]:
    """Validate manifest using Pydantic model."""
    if not HAS_PYDANTIC:
        return False, ["Pydantic model not available"]

    try:
        RunManifest.model_validate(manifest)
        return True, []
    except Exception as e:
        return False, [str(e)]


def validate_manifest(manifest_path: Path) -> Tuple[bool, List[str]]:
    """Validate a single manifest file."""
    if not manifest_path.exists():
        return False, [f"File not found: {manifest_path}"]

    try:
        manifest = json.loads(manifest_path.read_text())
    except json.JSONDecodeError as e:
        return False, [f"Invalid JSON: {e}"]

    # Try jsonschema first, fall back to Pydantic
    if HAS_JSONSCHEMA:
        schema = load_schema()
        return validate_with_jsonschema(manifest, schema)
    elif HAS_PYDANTIC:
        return validate_with_pydantic(manifest)
    else:
        return False, ["No validation library available (install jsonschema or pydantic)"]


def find_all_manifests(workspace: Path) -> List[Path]:
    """Find all manifest files in the workspace."""
    manifests = []

    # Check artifacts/runs/
    artifacts_dir = workspace / "artifacts" / "runs"
    if artifacts_dir.exists():
        manifests.extend(artifacts_dir.glob("*.json"))

    # Check ops/traces/ for .manifest.yaml files
    traces_dir = workspace / "ops" / "traces"
    if traces_dir.exists():
        manifests.extend(traces_dir.glob("*.manifest.yaml"))

    return sorted(manifests)


def main():
    parser = argparse.ArgumentParser(description="Validate run manifests")
    parser.add_argument("manifest", nargs="?", type=Path, help="Manifest file to validate")
    parser.add_argument("--all", action="store_true", help="Validate all manifests in workspace")
    parser.add_argument("--workspace", type=Path, default=Path.cwd(), help="Workspace root")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if args.all:
        manifests = find_all_manifests(args.workspace)
        if not manifests:
            print("No manifests found")
            sys.exit(0)
    elif args.manifest:
        manifests = [args.manifest]
    else:
        parser.print_help()
        sys.exit(1)

    results = []
    all_valid = True

    for manifest_path in manifests:
        valid, errors = validate_manifest(manifest_path)
        results.append({
            "path": str(manifest_path),
            "valid": valid,
            "errors": errors
        })
        if not valid:
            all_valid = False

    if args.json:
        print(json.dumps({"valid": all_valid, "results": results}, indent=2))
    else:
        for r in results:
            status = "✅" if r["valid"] else "❌"
            print(f"{status} {r['path']}")
            for error in r["errors"]:
                print(f"   {error}")

    sys.exit(0 if all_valid else 1)


if __name__ == "__main__":
    main()
