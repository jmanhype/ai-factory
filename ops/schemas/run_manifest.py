"""
AI Factory Run Manifest Schema (Pydantic v2)

Canonical run manifest pointer (control-plane) to payload-plane evidence.
Keep this small + stable. Put large logs, traces, reports in payload.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


Sha = str
GateStatus = Literal["pass", "fail", "skip", "error"]
RunStatus = Literal["success", "failed", "error"]


class GitRef(BaseModel):
    """Reference to a git repository state."""
    repo: str = Field(min_length=1)
    git_sha: Sha = Field(pattern=r"^[0-9a-f]{7,40}$")
    remote: Optional[str] = None


class RefWithPath(BaseModel):
    """Reference to a file within a git repository."""
    path: str = Field(min_length=1)
    git_sha: Sha = Field(pattern=r"^[0-9a-f]{7,40}$")


class ProcedureRef(BaseModel):
    """Reference to an execution procedure."""
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    entrypoint: Optional[str] = None


class PayloadFiles(BaseModel):
    """Well-known files inside the payload directory."""
    trace: Optional[str] = None
    metrics: Optional[str] = None
    report: Optional[str] = None
    env_lock: Optional[str] = None


class PayloadRef(BaseModel):
    """Reference to the payload directory containing run artifacts."""
    data_root_env: str = Field(min_length=1)
    relpath: str = Field(min_length=1)
    uri: str = Field(min_length=1)
    files: Optional[PayloadFiles] = None


class ArtifactRepoRef(BaseModel):
    """Reference to an artifact repository produced/modified by a run."""
    name: str = Field(min_length=1)
    worktree_path: Optional[str] = None
    remote: Optional[str] = None
    branch: str = Field(min_length=1)
    commit_sha: Sha = Field(pattern=r"^[0-9a-f]{7,40}$")


class GateResult(BaseModel):
    """Result of a single gate check."""
    name: str = Field(min_length=1)
    status: GateStatus
    duration_ms: Optional[int] = Field(default=None, ge=0)
    details: Optional[Dict[str, Any]] = None


class ProtocolRef(BaseModel):
    """Reference to a reasoning protocol used during a run."""
    protocol_id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    path: Optional[str] = None  # e.g., ops/protocols/reasoning/shortest_path.v0.1.0.yaml
    instruction_hash: Optional[str] = None  # SHA256 of instruction_block for integrity


class PromptConfig(BaseModel):
    """Configuration applied to prompts during the run."""
    protocols_used: Optional[List[ProtocolRef]] = None
    decoy_removed: Optional[bool] = None
    nondeterminism_disabled: Optional[bool] = None
    replay_mode: Optional[Literal["live", "replay", "strict"]] = None


class PromotionState(BaseModel):
    """State of promotion for a run."""
    eligible: bool
    pr_url: Optional[str] = None
    merged: bool
    release_tag: Optional[str] = None
    merge_commit_sha: Optional[Sha] = Field(default=None, pattern=r"^[0-9a-f]{7,40}$")
    tagged_at: Optional[datetime] = None


class RunManifest(BaseModel):
    """
    Canonical run manifest pointer (control-plane) to payload-plane evidence.
    Keep this small + stable. Put large logs, traces, reports in payload.
    """

    manifest_version: str = Field(
        pattern=r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?$"
    )
    run_id: str = Field(min_length=1)
    created_at: datetime
    ended_at: Optional[datetime] = None
    status: Optional[RunStatus] = None

    workspace: GitRef
    spec: RefWithPath
    task: RefWithPath
    procedure: ProcedureRef
    payload: PayloadRef

    artifact_repo: Optional[ArtifactRepoRef] = None

    # Protocol/prompt configuration (v0.1.2+)
    prompt_config: Optional[PromptConfig] = None

    gates: List[GateResult] = Field(min_length=1)
    promotion: PromotionState

    environment: Optional[Dict[str, Any]] = None
    extensions: Optional[Dict[str, Any]] = None

    def is_promotable(self) -> bool:
        """Check if the run is eligible for promotion (no failed gates)."""
        if not self.promotion.eligible:
            return False
        return all(g.status in ("pass", "skip") for g in self.gates)

    def gate_summary(self) -> Dict[str, int]:
        """Return counts by gate status."""
        summary = {"pass": 0, "fail": 0, "skip": 0, "error": 0}
        for g in self.gates:
            summary[g.status] += 1
        return summary
