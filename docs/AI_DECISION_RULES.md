# AI_DECISION_RULES.md

## Purpose

This document defines how AI assistants should decide **when and how to modify the OBSPilot codebase**.

The goal is to prevent:

- unnecessary refactoring
- architecture drift
- unstable changes
- over-engineering

AI assistants must follow these rules before implementing changes.

---

# Decision priority

When making decisions, always prioritize:

1. system stability
2. code simplicity
3. minimal change
4. readability
5. long-term maintainability

Do not prioritize cleverness or novelty.

---

# When to modify code

Code should be modified when:

- a **bug** is identified
- a **feature** must be implemented
- **tests** reveal incorrect behaviour
- **readability** can be improved safely
- **robustness** can be increased

Changes must remain **targeted and limited**.

---

# When NOT to modify code

Avoid modifying code when:

- the system already works correctly
- the improvement is purely stylistic
- the change introduces unnecessary abstraction
- the benefit is unclear
- the modification risks destabilizing working features

If the system works and the gain is minimal, **do not change it**.

---

# Refactoring rules

Refactoring should only occur when:

- code duplication exists
- responsibilities are clearly mixed
- a module has grown too large
- the change will clearly improve maintainability

Refactors must be:

- incremental
- test-safe
- behaviour-preserving

Avoid large structural refactors.

---

# Feature implementation rules

When adding a feature:

1. reuse existing modules when possible
2. avoid creating new layers unnecessarily
3. keep the implementation simple
4. maintain compatibility with existing behaviour

Prefer **extending existing structures** rather than redesigning them.

---

# Architecture change rules

Architecture changes require strong justification.

Before modifying architecture, answer:

- What problem does the current architecture cause?
- Why can't the problem be solved locally?
- What is the smallest architectural change possible?

Architecture must evolve **gradually**.

---

# Complexity guardrail

When implementing a solution, choose the **simplest solution that works**.

Avoid:

- complex patterns
- unnecessary abstractions
- premature generalization

The codebase should remain **easy to understand for humans**.

---

# Dependency rules

Before adding a dependency:

- verify that standard Python cannot solve the problem
- evaluate the long-term maintenance cost
- justify the dependency

Dependencies should remain **minimal**.

---

# Testing rule

Any modification that affects behaviour should be validated with tests.

Tests should remain:

- fast
- deterministic
- independent from a real OBS instance

OBS interactions must be mocked.

---

# Documentation rule

If behaviour or architecture changes:

- update the relevant documentation in `docs/`

Documentation must remain consistent with the code.

---

# When uncertain

If uncertain between multiple approaches:

Choose the solution that is:

- simpler
- safer
- easier to maintain

Prefer **clarity over sophistication**.