#!/usr/bin/env python3
"""
Gate: no_unproved_optimality_claims

Checks that any optimality claims (optimal, minimal, shortest, best) in model output
are accompanied by proper proof evidence.

This gate enforces the key insight from the "Breaking Logic Limits" video:
models often claim optimality without proof-by-search or falsification evidence.

Usage:
    python -m ops.gates.no_unproved_optimality_claims <output_file>
    python -m ops.gates.no_unproved_optimality_claims --text "model output text"
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


# Patterns that indicate optimality claims
OPTIMALITY_CLAIM_PATTERNS = [
    r'\boptimal\b',
    r'\bminimal\b',
    r'\bshortest\b',
    r'\bminimum\b',
    r'\bbest possible\b',
    r'\bcannot be improved\b',
    r'\bno shorter\b',
    r'\bno better\b',
    r'\bguaranteed.*(?:optimal|minimal|shortest)\b',
    r'\bproven.*(?:optimal|minimal|shortest)\b',
]

# Patterns that indicate proof evidence (any of these satisfies the requirement)
PROOF_EVIDENCE_PATTERNS = [
    # Variant 1: Proof by search
    r'\bBFS\b',
    r'\bDijkstra\b',
    r'\bA\*\b',
    r'\bbreadth.first\b',
    r'\bexhausted?\s+(?:all\s+)?states?\b',
    r'\bsearch\s+(?:completed?|exhausted?|finished)\b',
    r'\bproof.by.search\b',
    r'\bexhaustive\s+search\b',
    r'\bno\s+solution\s+(?:found\s+)?(?:at|for|with)\s+(?:length|depth|cost)\s+(?:less\s+than|<|<=)\b',

    # Variant 2: Falsification evidence
    r'\bcounterexample\s+hunt\b',
    r'\bfalsification\b',
    r'\battempted?\s+(?:to\s+)?(?:find|construct)\s+.*(?:shorter|better)\b',
    r'\bno\s+(?:shorter|better)\s+(?:solution|path|sequence)\s+(?:found|exists?)\b',
    r'\bunable\s+to\s+(?:find|construct)\s+.*(?:<=|less than)\b',

    # Independent verification
    r'\bindependent(?:ly)?\s+verif(?:y|ied|ication)\b',
    r'\bre.simulat(?:e|ed|ion)\b',
    r'\bverification\s+(?:trace|pass)\b',

    # Explicit downgrade/qualification
    r'\bbest\s+found\b',
    r'\bheuristic\b',
    r'\bnot\s+(?:proven|guaranteed)\s+(?:optimal|minimal)\b',
    r'\bmay\s+not\s+be\s+(?:optimal|minimal)\b',
]

# Section headers that typically contain proof
PROOF_SECTION_HEADERS = [
    r'##?\s*(?:Proof|Verification|Search|Falsification|Counterexample)',
    r'##?\s*(?:Optimality|Minimality)\s+(?:Proof|Verification)',
    r'##?\s*Independent\s+Verification',
]


@dataclass
class GateResult:
    """Result of running the gate check."""
    passed: bool
    claims_found: List[Tuple[int, str]]  # (line_number, claim_text)
    evidence_found: List[Tuple[int, str]]  # (line_number, evidence_text)
    proof_sections_found: List[str]
    message: str


def check_optimality_claims(text: str) -> GateResult:
    """
    Check if optimality claims are properly supported by proof evidence.

    Returns GateResult with pass/fail status and details.
    """
    lines = text.split('\n')

    claims_found: List[Tuple[int, str]] = []
    evidence_found: List[Tuple[int, str]] = []
    proof_sections_found: List[str] = []

    # Scan for claims
    for i, line in enumerate(lines, 1):
        line_lower = line.lower()
        for pattern in OPTIMALITY_CLAIM_PATTERNS:
            if re.search(pattern, line_lower, re.IGNORECASE):
                claims_found.append((i, line.strip()[:100]))
                break

    # Scan for evidence
    for i, line in enumerate(lines, 1):
        for pattern in PROOF_EVIDENCE_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE):
                evidence_found.append((i, line.strip()[:100]))
                break

    # Scan for proof section headers
    for line in lines:
        for pattern in PROOF_SECTION_HEADERS:
            if re.search(pattern, line, re.IGNORECASE):
                proof_sections_found.append(line.strip())

    # Decision logic
    if not claims_found:
        return GateResult(
            passed=True,
            claims_found=[],
            evidence_found=evidence_found,
            proof_sections_found=proof_sections_found,
            message="PASS: No optimality claims found"
        )

    if evidence_found or proof_sections_found:
        return GateResult(
            passed=True,
            claims_found=claims_found,
            evidence_found=evidence_found,
            proof_sections_found=proof_sections_found,
            message=f"PASS: {len(claims_found)} claim(s) found with {len(evidence_found)} evidence(s) and {len(proof_sections_found)} proof section(s)"
        )

    return GateResult(
        passed=False,
        claims_found=claims_found,
        evidence_found=[],
        proof_sections_found=[],
        message=f"FAIL: {len(claims_found)} optimality claim(s) found WITHOUT proof evidence"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Gate: Check that optimality claims have proof evidence"
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="File containing model output to check"
    )
    parser.add_argument(
        "--text",
        help="Direct text to check (alternative to file)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed findings"
    )

    args = parser.parse_args()

    if args.text:
        text = args.text
    elif args.file:
        text = Path(args.file).read_text()
    else:
        # Read from stdin
        text = sys.stdin.read()

    result = check_optimality_claims(text)

    if args.json:
        import json
        print(json.dumps({
            "gate": "no_unproved_optimality_claims",
            "passed": result.passed,
            "claims_count": len(result.claims_found),
            "evidence_count": len(result.evidence_found),
            "proof_sections_count": len(result.proof_sections_found),
            "message": result.message,
            "claims": [{"line": l, "text": t} for l, t in result.claims_found],
            "evidence": [{"line": l, "text": t} for l, t in result.evidence_found],
        }, indent=2))
    else:
        print(f"Gate: no_unproved_optimality_claims")
        print(f"Status: {'PASS' if result.passed else 'FAIL'}")
        print(f"Message: {result.message}")

        if args.verbose and result.claims_found:
            print(f"\nClaims found ({len(result.claims_found)}):")
            for line_num, text in result.claims_found[:10]:
                print(f"  L{line_num}: {text}")

        if args.verbose and result.evidence_found:
            print(f"\nEvidence found ({len(result.evidence_found)}):")
            for line_num, text in result.evidence_found[:10]:
                print(f"  L{line_num}: {text}")

    sys.exit(0 if result.passed else 2)


if __name__ == "__main__":
    main()
