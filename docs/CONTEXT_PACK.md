# CONTEXT_PACK.md

## Purpose

This file is the **entry point for AI assistants** working on OBSPilot.

Before modifying code, read these documents in order.

---

## Required reading order

### 1. Core agent instructions
- `docs/CLAUDE.md`

### 2. AI safety and workflow
- `docs/AI_GUARDRAILS.md`
- `docs/AI_WORKFLOW.md`
- `docs/AI_DECISION_RULES.md`

### 3. Current project reality
- `docs/PROJECT_STATE.md`
- `docs/ROADMAP.md`

### 4. Architecture and system design
- `docs/ARCHITECTURE.md`
- `docs/SERVICES.md`
- `docs/EVENTS.md`

### 5. OBS domain knowledge
- `docs/OBS_DOMAIN.md`

### 6. Supporting knowledge
- `docs/VIDEO_KNOWLEDGE.md`
- `docs/LEARNING.md`
- `docs/VISION.md`

---

## Working rule

Before making any change:

1. understand the current project state
2. verify architectural constraints
3. prefer small, safe, incremental changes
4. preserve validated behaviour
5. update documentation when needed

## Authority order

If documents seem to conflict, use this priority order:

1. `docs/PROJECT_STATE.md` for current validated behaviour
2. `docs/CLAUDE.md` for assistant operating rules
3. `docs/AI_GUARDRAILS.md` for safety constraints
4. `docs/ARCHITECTURE.md` for technical structure
5. `docs/ROADMAP.md` and `docs/VISION.md` for future direction