# ADR-003: Spec-Driven Artifact Definitions

**Status**: Accepted
**Date**: 2025-12-25
**Decision Makers**: speed

## Context

Artifacts need contracts that define what they are, what they must do, and how to verify compliance. Without explicit contracts, agents interpret requirements loosely and quality drifts.

## Decision

**Every artifact implements a versioned spec. Specs are machine-readable YAML with explicit acceptance criteria.**

Spec structure:
```yaml
apiVersion: speckit/v1
kind: ArtifactSpec
metadata:
  name: <artifact-name>
  version: <semver>
  owner: <owner>

spec:
  description: |
    What this artifact is and why it exists.

  artifacts:
    - type: repo|dataset|model|benchmark
      name: <name>
      license: <license>

  structure:
    - path/to/required/dir/
    - path/to/required/file.py

  interfaces:
    cli:
      - "command --flag <arg>"
    python:
      - "from module import function"

  acceptance_criteria:
    - Criterion 1 (testable)
    - Criterion 2 (testable)

  benchmarks_required:
    - benchmark_name: "description of what must pass"

  promotion_criteria:
    - All acceptance_criteria pass
    - All benchmarks_required pass
    - CHANGELOG updated
```

## Rationale

Spec-driven development enables:
- **Machine-operable automation**: Agents can check compliance
- **Consistent evaluation**: Same criteria every time
- **Clear contracts**: No ambiguity about "done"
- **Versioned evolution**: Specs can change with migration paths

## Alternatives Considered

### Prose-Only Documentation
- **Pros**: Easier to write, more expressive
- **Cons**: Ambiguous, not machine-checkable, drifts from reality
- **Rejected**: Humans can read specs; machines can't read prose reliably

### Code-First Implicit Contracts
- **Pros**: Code is the spec
- **Cons**: Intent is hidden, hard to reason about without running
- **Rejected**: Agents can't infer intent from code

### OpenAPI/JSON Schema Only
- **Pros**: Industry standard
- **Cons**: Only covers interfaces, not acceptance or promotion
- **Partial adoption**: Use for API definitions within specs

## Consequences

- Upfront discipline required to write specs
- Specs must be maintained as artifacts evolve
- Automation becomes reliable and auditable
- New artifact types require new specs (which is correct)

## Implementation

Specs live in `specs/<artifact-name>.yaml` and are validated by:
```python
from speckit import validate_spec, check_compliance

spec = validate_spec("specs/context-bench.yaml")
compliance = check_compliance(repo_path="repos/context-bench", spec=spec)
assert compliance.passed, compliance.failures
```
