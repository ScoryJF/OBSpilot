# AI_WORKFLOW.md

## Purpose

This document defines the **standard workflow AI assistants must follow**
when working on the OBSPilot codebase.

The goal is to ensure:

- safe modifications
- clear reasoning
- incremental improvements
- minimal risk to the working system

AI assistants must follow this workflow before modifying the code.

---

# Standard workflow

Every task must follow this sequence:

1. ANALYZE
2. PLAN
3. IMPLEMENT
4. VERIFY
5. REPORT

Do not skip steps.

---

# 1. ANALYZE

Before proposing changes:

- read the relevant files
- understand the current behaviour
- identify the part of the system involved
- check existing tests
- verify related documentation in `docs/`

Questions to answer:

- What does the current code do?
- Where is the logic implemented?
- What problem must be solved?

Avoid guessing.

---

# 2. PLAN

Before writing code, describe the plan.

The plan must include:

- files to modify
- type of modification
- expected behaviour
- potential risks

The plan should favor **small and safe changes**.

Avoid large refactors unless clearly necessary.

---

# 3. IMPLEMENT

Implement the changes.

Rules:

- follow project architecture
- keep the code simple
- avoid unnecessary abstractions
- respect guardrails defined in `AI_GUARDRAILS.md`

Changes should remain **focused and minimal**.

---

# 4. VERIFY

After implementing changes:

- check that tests pass
- confirm that the behaviour remains correct
- ensure that no architecture rule is violated
- verify documentation consistency

If behaviour changes intentionally, document it.

---

# 5. REPORT

Provide a clear summary of the work.

The report must include:

- files modified
- changes made
- reason for the change
- potential future improvements

Keep explanations concise and factual.

---

# Refactoring workflow

For refactors:

1. explain the problem
2. show why the current structure is insufficient
3. propose minimal structural changes
4. verify that behaviour remains unchanged

Avoid rewriting large parts of the project.

---

# When unsure

Prefer:

- smaller changes
- clearer code
- incremental improvements

The stability of the project is more important than clever solutions.