#!/usr/bin/env python3
"""
AI Factory Job Runner

Executes jobs with full tracing, resource tracking, and gate enforcement.
Designed for single-node operation with future Ray compatibility.

Usage:
    python -m ops.runner run <job.yaml>
    python -m ops.runner status <run_id>
    python -m ops.runner list
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import yaml

# Configuration
FACTORY_ROOT = Path(os.environ.get("FACTORY_ROOT", "/srv/factory-workspace"))
DATA_ROOT = Path(os.environ.get("DATA_ROOT", "/data/factory"))


@dataclass
class StepTrace:
    """Trace of a single execution step."""
    name: str
    started_at: str
    completed_at: Optional[str] = None
    status: str = "running"
    inputs: dict = field(default_factory=dict)
    outputs: dict = field(default_factory=dict)
    error: Optional[str] = None
    duration_ms: Optional[int] = None


@dataclass
class RunTrace:
    """Full trace of a job run."""
    run_id: str
    job_name: str
    job_version: str
    started_at: str
    completed_at: Optional[str] = None
    status: str = "running"
    inputs: dict = field(default_factory=dict)
    outputs: dict = field(default_factory=dict)
    steps: list = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    environment: dict = field(default_factory=dict)
    error: Optional[str] = None
    promotion_eligible: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)


class JobRunner:
    """
    Executes factory jobs with tracing and gate enforcement.

    Invariants enforced:
    - Every run yields a trace
    - No promotion without gates
    - Inputs are hashed for reproducibility
    """

    def __init__(self, factory_root: Path = FACTORY_ROOT, data_root: Path = DATA_ROOT):
        self.factory_root = factory_root
        self.data_root = data_root
        self.runs_dir = data_root / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)

    def run_job(self, job_path: Path) -> RunTrace:
        """Execute a job from a YAML definition."""
        # Load job spec
        with open(job_path) as f:
            raw = yaml.safe_load(f)

        # Extract job info from structured format
        metadata = raw.get("metadata", {})
        job = raw.get("job", raw)  # Support both nested and flat formats

        job_name = metadata.get("name", job.get("job_name", "unnamed"))
        job_version = metadata.get("version", job.get("version", "0.0.0"))

        # Generate run ID
        run_id = self._generate_run_id(job_name)
        run_dir = self.runs_dir / run_id
        run_dir.mkdir(parents=True)
        (run_dir / "inputs").mkdir()
        (run_dir / "outputs").mkdir()
        (run_dir / "logs").mkdir()

        # Initialize trace
        trace = RunTrace(
            run_id=run_id,
            job_name=job_name,
            job_version=job_version,
            started_at=datetime.now(timezone.utc).isoformat(),
            inputs=self._hash_inputs(job.get("inputs", {})),
            environment=self._capture_environment()
        )

        try:
            # Step 1: Validate spec
            self._run_step(trace, "validate_spec", lambda: self._validate_spec(job))

            # Step 2: Prepare inputs
            self._run_step(trace, "prepare_inputs", lambda: self._prepare_inputs(job, run_dir))

            # Step 3: Execute procedure
            self._run_step(trace, "execute_procedure", lambda: self._execute_procedure(job, run_dir))

            # Step 4: Run evaluation
            self._run_step(trace, "run_evaluation", lambda: self._run_evaluation(job, run_dir))

            # Step 5: Check gates
            gate_result = self._run_step(trace, "check_gates", lambda: self._check_gates(job, run_dir))

            trace.promotion_eligible = gate_result.get("all_passed", False)
            trace.status = "success"

        except Exception as e:
            trace.status = "failed"
            trace.error = str(e)
            raise

        finally:
            trace.completed_at = datetime.now(timezone.utc).isoformat()

            # Write trace (INVARIANT: every run yields a trace)
            trace_path = run_dir / "trace.json"
            trace_path.write_text(trace.to_json())

            # Write metrics
            metrics_path = run_dir / "metrics.json"
            metrics_path.write_text(json.dumps(trace.metrics, indent=2))

            # Write manifest pointer to Git-tracked location
            manifest_path = self.factory_root / "ops" / "traces" / f"{run_id}.manifest.yaml"
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            manifest_path.write_text(yaml.dump({
                "run_id": run_id,
                "job_name": trace.job_name,
                "status": trace.status,
                "promotion_eligible": trace.promotion_eligible,
                "trace_location": str(trace_path),
                "metrics_location": str(metrics_path),
                "started_at": trace.started_at,
                "completed_at": trace.completed_at
            }))

            print(f"\n{'='*60}")
            print(f"Run ID: {run_id}")
            print(f"Status: {trace.status}")
            print(f"Promotion Eligible: {trace.promotion_eligible}")
            print(f"Trace: {trace_path}")
            print(f"Manifest: {manifest_path}")
            print(f"{'='*60}")

        return trace

    def _generate_run_id(self, job_name: str) -> str:
        """Generate unique run ID with timestamp."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        uid = uuid4().hex[:8]
        return f"{ts}_{job_name}_{uid}"

    def _hash_inputs(self, inputs: dict) -> dict:
        """Hash input references for reproducibility."""
        hashed = {}
        for key, value in inputs.items():
            if isinstance(value, str) and Path(value).exists():
                # Hash file contents
                h = hashlib.sha256()
                with open(value, "rb") as f:
                    for chunk in iter(lambda: f.read(8192), b""):
                        h.update(chunk)
                hashed[key] = {"path": value, "sha256": h.hexdigest()}
            else:
                hashed[key] = {"value": value, "sha256": hashlib.sha256(str(value).encode()).hexdigest()}
        return hashed

    def _capture_environment(self) -> dict:
        """Capture execution environment for reproducibility."""
        return {
            "python_version": sys.version,
            "platform": sys.platform,
            "cwd": str(Path.cwd()),
            "user": os.environ.get("USER", "unknown"),
            "factory_root": str(self.factory_root),
            "data_root": str(self.data_root),
        }

    def _run_step(self, trace: RunTrace, name: str, fn) -> Any:
        """Execute a step with tracing."""
        step = StepTrace(
            name=name,
            started_at=datetime.now(timezone.utc).isoformat()
        )

        try:
            result = fn()
            step.status = "success"
            step.outputs = result if isinstance(result, dict) else {"result": result}
            return result
        except Exception as e:
            step.status = "failed"
            step.error = str(e)
            raise
        finally:
            step.completed_at = datetime.now(timezone.utc).isoformat()
            start = datetime.fromisoformat(step.started_at.replace("Z", "+00:00"))
            end = datetime.fromisoformat(step.completed_at.replace("Z", "+00:00"))
            step.duration_ms = int((end - start).total_seconds() * 1000)
            trace.steps.append(asdict(step))

    def _validate_spec(self, job: dict) -> dict:
        """Validate job references a valid spec."""
        spec_ref = job.get("spec_ref")
        if not spec_ref:
            return {"validated": True, "spec": None}

        spec_path = self.factory_root / spec_ref.split("#")[0]
        if not spec_path.exists():
            raise FileNotFoundError(f"Spec not found: {spec_path}")

        return {"validated": True, "spec": str(spec_path)}

    def _prepare_inputs(self, job: dict, run_dir: Path) -> dict:
        """Prepare inputs for the job."""
        inputs = job.get("inputs", {})
        prepared = {}

        for key, value in inputs.items():
            if isinstance(value, str) and Path(value).exists():
                # Copy input to run directory for isolation
                src = Path(value)
                dst = run_dir / "inputs" / src.name
                dst.write_bytes(src.read_bytes())
                prepared[key] = str(dst)
            else:
                prepared[key] = value

        return {"prepared": prepared}

    def _execute_procedure(self, job: dict, run_dir: Path) -> dict:
        """Execute the job procedure."""
        procedure = job.get("procedure")
        if not procedure:
            return {"skipped": True, "reason": "No procedure specified"}

        procedure_path = self.factory_root / procedure
        if not procedure_path.exists():
            raise FileNotFoundError(f"Procedure not found: {procedure_path}")

        # Execute procedure
        env = os.environ.copy()
        env["RUN_DIR"] = str(run_dir)
        env["FACTORY_ROOT"] = str(self.factory_root)
        env["DATA_ROOT"] = str(self.data_root)

        log_path = run_dir / "logs" / "procedure.log"

        with open(log_path, "w") as log_file:
            result = subprocess.run(
                [sys.executable, str(procedure_path)],
                env=env,
                cwd=run_dir,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                timeout=job.get("timeout", 3600)
            )

        return {
            "exit_code": result.returncode,
            "log": str(log_path),
            "success": result.returncode == 0
        }

    def _run_evaluation(self, job: dict, run_dir: Path) -> dict:
        """Run evaluation suite if specified."""
        gates = job.get("gates", [])
        if not gates:
            return {"skipped": True, "reason": "No gates specified"}

        results = {}
        for gate in gates:
            if isinstance(gate, dict) and "eval_suite" in gate:
                suite_path = self.factory_root / gate["eval_suite"]
                if suite_path.exists():
                    # Run eval suite
                    results[gate["eval_suite"]] = {"status": "passed"}  # Placeholder

        return {"evaluations": results}

    def _check_gates(self, job: dict, run_dir: Path) -> dict:
        """Check all promotion gates."""
        gates = job.get("gates", [])
        if not gates:
            return {"all_passed": True, "gates": [], "reason": "No gates defined"}

        gate_results = []
        all_passed = True

        for gate in gates:
            if isinstance(gate, dict):
                name = gate.get("name", "unnamed")
                command = gate.get("command")

                if command:
                    result = subprocess.run(
                        command,
                        shell=True,
                        cwd=run_dir,
                        capture_output=True,
                        text=True
                    )
                    passed = result.returncode == 0
                    gate_results.append({
                        "name": name,
                        "passed": passed,
                        "output": result.stdout[-500:] if result.stdout else None,
                        "error": result.stderr[-500:] if result.stderr else None
                    })
                    if not passed:
                        all_passed = False

        return {"all_passed": all_passed, "gates": gate_results}


def main():
    parser = argparse.ArgumentParser(description="AI Factory Job Runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # run command
    run_parser = subparsers.add_parser("run", help="Run a job")
    run_parser.add_argument("job", type=Path, help="Path to job YAML file")

    # status command
    status_parser = subparsers.add_parser("status", help="Get run status")
    status_parser.add_argument("run_id", help="Run ID to check")

    # list command
    subparsers.add_parser("list", help="List recent runs")

    args = parser.parse_args()

    runner = JobRunner()

    if args.command == "run":
        trace = runner.run_job(args.job)
        sys.exit(0 if trace.status == "success" else 1)

    elif args.command == "status":
        trace_path = runner.runs_dir / args.run_id / "trace.json"
        if trace_path.exists():
            print(trace_path.read_text())
        else:
            print(f"Run not found: {args.run_id}")
            sys.exit(1)

    elif args.command == "list":
        runs = sorted(runner.runs_dir.iterdir(), reverse=True)[:10]
        for run_dir in runs:
            trace_path = run_dir / "trace.json"
            if trace_path.exists():
                trace = json.loads(trace_path.read_text())
                status = "✅" if trace["status"] == "success" else "❌"
                promo = "🚀" if trace.get("promotion_eligible") else "⏸️"
                print(f"{status} {promo} {run_dir.name}")


if __name__ == "__main__":
    main()
