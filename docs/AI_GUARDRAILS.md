# AI_GUARDRAILS.md

## Purpose

This document defines **safety rules for AI assistants** modifying the OBSPilot codebase.

The goal is to **protect the stability and simplicity of the project** while allowing incremental improvements.

AI assistants must follow these rules when proposing or implementing changes.

---

# Core principle

The project must remain:

- simple
- stable
- understandable
- incremental

Avoid introducing unnecessary complexity.

---

# Golden rule

**Do not break the working system.**

If unsure, prefer **smaller and safer changes**.

---

# Allowed changes

AI assistants are encouraged to:

- fix bugs
- improve code readability
- add tests
- improve documentation
- implement small features
- improve robustness

Changes should remain **small and targeted**.

---

# Changes that require strong justification

Avoid unless clearly necessary:

- large refactors
- moving many files
- changing architecture layers
- introducing new frameworks
- adding heavy dependencies

If such a change is proposed, explain:

- why it is necessary
- what problem it solves
- why simpler solutions are not sufficient

---

# Architecture protection

The following responsibilities must remain separated:

UI → user interaction

Services → application logic

OBS client → OBS communication

DB → persistence

Do not mix these responsibilities.

Examples of forbidden patterns:

- OBS calls inside UI widgets
- business logic inside obs_client
- database logic inside UI

---

# Layout system protection

The layout system must follow this pipeline:

LayoutMode → LayoutSpec → apply_scene_layout()

Rules:

- layout computation must remain pure logic
- OBS commands must remain isolated
- UI must not compute layouts

---

# File size guardrail

Avoid creating very large files.

Recommended guideline:

- keep files under **400–500 lines**
- split modules when responsibilities grow

---

# Dependency policy

Avoid adding dependencies unless clearly justified.

Before adding a dependency:

- check if the feature can be implemented with standard Python
- explain why the dependency is needed

---

# Testing policy

Important behaviour must be covered by **pytest tests**.

Tests must:

- run quickly
- not require a real OBS instance
- mock OBS interactions

---

# Refactoring policy

Refactors must be:

- incremental
- behaviour-preserving
- test-safe

Avoid rewriting large parts of the codebase.

---

# Documentation policy

When modifying architecture or important behaviour:

- update relevant documentation in `docs/`
- keep documentation consistent with the code

---

# When unsure

Prefer:

- simpler solution
- smaller change
- clearer code
The project prioritizes **clarity and robustness over cleverness**.