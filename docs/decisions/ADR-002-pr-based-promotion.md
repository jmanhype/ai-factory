# ADR-002: PR-Based Promotion (Even Solo)

**Status**: Accepted
**Date**: 2025-12-25
**Decision Makers**: speed

## Context

When should generated artifacts become "official"? The factory produces candidate repos, but we need a gate between "generated" and "promoted."

## Decision

**All promotions go through Pull Requests with mandatory gate checks.**

Even when working solo, every artifact promotion:
1. Creates a branch with changes
2. Opens a PR
3. Attaches eval report links
4. Requires all gates to pass
5. Merges only after explicit approval
6. Tags release on merge

## Rationale

PRs provide:
- **Review checkpoint**: Pause before shipping
- **Audit trail**: Undeniable history of what was promoted when
- **Gate enforcement**: CI can block bad promotions
- **Separation of concerns**: "Generated" ≠ "Shipped"

## Alternatives Considered

### Direct Commits to Main
- **Pros**: Faster, less ceremony
- **Cons**: No checkpoint, easy to ship garbage, no audit
- **Rejected**: Violates "no promotion without gates" invariant

### "Ship When It Feels Right"
- **Pros**: Maximum velocity
- **Cons**: Entropy, drift, unreproducible state
- **Rejected**: This is how projects die

### Automated Merge on Gate Pass
- **Pros**: Fully autonomous
- **Cons**: No human checkpoint, risky for early factory
- **Deferred**: May enable later with high confidence

## Consequences

- Slightly more ceremony per promotion
- Clear separation between "candidate" and "artifact"
- Agents cannot silently ship
- History is always reconstructible

## Implementation

Promotion workflow:
```yaml
# ops/promotion/standard.yaml
steps:
  - name: create_branch
    command: git checkout -b release/v${VERSION}

  - name: commit_changes
    command: git add . && git commit -m "Release v${VERSION}"

  - name: push_branch
    command: git push -u origin release/v${VERSION}

  - name: open_pr
    command: gh pr create --title "Release v${VERSION}" --body-file ${RELEASE_NOTES}

  - name: await_gates
    wait_for:
      - ci/tests
      - ci/eval-suite
      - ci/regression

  - name: merge
    requires: manual_approval OR auto_merge_enabled
    command: gh pr merge --squash

  - name: tag
    command: git tag v${VERSION} && git push --tags
```
