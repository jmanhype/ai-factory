#!/usr/bin/env python3
"""
Protocol Loader

Loads protocol cards and prepares them for injection into prompts.

Usage:
    from ops.protocols.loader import load_protocol, inject_protocols

    protocol = load_protocol("shortest_path_state_space_search@0.1.0")
    augmented_prompt = inject_protocols(base_prompt, [protocol])
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any

import yaml


@dataclass
class Protocol:
    """Loaded protocol card ready for injection."""
    protocol_id: str
    version: str
    path: Path
    intent: str
    when_to_use: List[str]
    required_outputs: List[str]
    instruction_block: str
    instruction_hash: str
    tool_contract: Optional[Dict[str, Any]] = None
    safety_notes: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_ref(self) -> Dict[str, str]:
        """Return a reference dict suitable for run manifest."""
        return {
            "protocol_id": self.protocol_id,
            "version": self.version,
            "path": str(self.path),
            "instruction_hash": self.instruction_hash
        }


def find_protocol_file(
    protocol_ref: str,
    protocols_dir: Optional[Path] = None
) -> Path:
    """
    Find a protocol file by reference.

    Args:
        protocol_ref: Either "protocol_id@version" or a direct path
        protocols_dir: Base directory for protocols (default: ops/protocols/)

    Returns:
        Path to the protocol YAML file

    Raises:
        FileNotFoundError if protocol cannot be found
    """
    if protocols_dir is None:
        protocols_dir = Path(__file__).parent

    # Check if it's a direct path
    direct_path = Path(protocol_ref)
    if direct_path.exists():
        return direct_path

    # Parse protocol_id@version format
    if "@" in protocol_ref:
        protocol_id, version = protocol_ref.rsplit("@", 1)
    else:
        protocol_id = protocol_ref
        version = "*"  # Find any version

    # Search for matching files
    for yaml_file in protocols_dir.rglob("*.yaml"):
        if protocol_id in yaml_file.stem:
            if version == "*" or f".v{version}" in yaml_file.stem or f"@{version}" in yaml_file.stem:
                return yaml_file

    # Try exact pattern
    pattern = f"{protocol_id}.v{version}.yaml"
    for yaml_file in protocols_dir.rglob(pattern):
        return yaml_file

    raise FileNotFoundError(
        f"Protocol not found: {protocol_ref} (searched in {protocols_dir})"
    )


def load_protocol(
    protocol_ref: str,
    protocols_dir: Optional[Path] = None
) -> Protocol:
    """
    Load a protocol card from YAML.

    Args:
        protocol_ref: Either "protocol_id@version" or a direct path
        protocols_dir: Base directory for protocols

    Returns:
        Protocol object ready for injection
    """
    path = find_protocol_file(protocol_ref, protocols_dir)

    with open(path) as f:
        data = yaml.safe_load(f)

    instruction_block = data.get("instruction_block", "")
    instruction_hash = hashlib.sha256(instruction_block.encode()).hexdigest()[:16]

    return Protocol(
        protocol_id=data["protocol_id"],
        version=data["version"],
        path=path,
        intent=data.get("intent", ""),
        when_to_use=data.get("when_to_use", []),
        required_outputs=data.get("required_outputs", []),
        instruction_block=instruction_block,
        instruction_hash=instruction_hash,
        tool_contract=data.get("tool_contract"),
        safety_notes=data.get("safety_notes"),
        metadata=data.get("metadata"),
    )


def inject_protocols(
    base_prompt: str,
    protocols: List[Protocol],
    injection_marker: str = "{{PROTOCOLS}}",
    append_if_no_marker: bool = True
) -> str:
    """
    Inject protocol instruction blocks into a prompt.

    Args:
        base_prompt: The base prompt to augment
        protocols: List of Protocol objects to inject
        injection_marker: Marker in prompt to replace with protocols
        append_if_no_marker: If True, append protocols if marker not found

    Returns:
        Augmented prompt with protocol instructions
    """
    if not protocols:
        return base_prompt

    # Build protocol section
    protocol_sections = []
    for p in protocols:
        section = f"""
## Reasoning Protocol: {p.protocol_id} (v{p.version})

**Intent**: {p.intent}

**Required Outputs**:
{chr(10).join(f"- {o}" for o in p.required_outputs)}

**Instructions**:
{p.instruction_block}
"""
        if p.safety_notes:
            section += f"""
**Safety Notes**:
{chr(10).join(f"- {n}" for n in p.safety_notes)}
"""
        protocol_sections.append(section.strip())

    protocol_text = "\n\n---\n\n".join(protocol_sections)
    protocol_block = f"""
<reasoning_protocols>
{protocol_text}
</reasoning_protocols>
"""

    # Inject
    if injection_marker in base_prompt:
        return base_prompt.replace(injection_marker, protocol_block)
    elif append_if_no_marker:
        return f"{base_prompt}\n\n{protocol_block}"
    else:
        return base_prompt


def list_protocols(protocols_dir: Optional[Path] = None) -> List[Dict[str, str]]:
    """
    List all available protocols.

    Returns:
        List of dicts with protocol_id, version, path, intent
    """
    if protocols_dir is None:
        protocols_dir = Path(__file__).parent

    results = []
    for yaml_file in protocols_dir.rglob("*.yaml"):
        try:
            with open(yaml_file) as f:
                data = yaml.safe_load(f)
            if "protocol_id" in data:
                results.append({
                    "protocol_id": data["protocol_id"],
                    "version": data.get("version", "0.0.0"),
                    "path": str(yaml_file),
                    "intent": data.get("intent", "")[:100],
                })
        except Exception:
            pass

    return sorted(results, key=lambda x: (x["protocol_id"], x["version"]))


if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) > 1:
        if sys.argv[1] == "list":
            protocols = list_protocols()
            print(json.dumps(protocols, indent=2))
        else:
            protocol = load_protocol(sys.argv[1])
            print(f"Protocol: {protocol.protocol_id}@{protocol.version}")
            print(f"Intent: {protocol.intent}")
            print(f"Hash: {protocol.instruction_hash}")
            print(f"\nInstruction block:\n{protocol.instruction_block[:500]}...")
    else:
        print("Usage: python -m ops.protocols.loader <protocol_ref>")
        print("       python -m ops.protocols.loader list")
