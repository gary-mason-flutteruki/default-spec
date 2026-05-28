# Skill Specification: [SKILL_NAME]

> **Template version:** 1.0  
> **Author:** Gary Mason  
> **Created:** [YYYY-MM-DD]  
> **Status:** `Draft` | `In Progress` | `Complete`

---

## 1. Overview

<!-- One paragraph describing what this skill does and when an AI agent invokes it. -->

**Purpose:**  
[Describe what problem this skill solves or what task it automates for the AI agent.]

**Trigger phrases:**  
<!-- List the natural-language phrases that should cause this skill to be invoked. -->
- "[trigger phrase 1]"
- "[trigger phrase 2]"
- "[trigger phrase 3]"

**Bundle:**  
`core` | `github` | `jira` | `spud` | `containerise` — [choose one]

---

## 2. Goals & Success Criteria

| # | Goal | Success Criteria |
|---|------|-----------------|
| 1 | [Primary goal] | [How you'll know it's achieved] |
| 2 | [Secondary goal] | [How you'll know it's achieved] |

---

## 3. Environment & Platform

| Attribute | Value |
|-----------|-------|
| **Platform** | macOS (local) |
| **Language** | Python `[VERSION e.g. 3.12+]` / Bash / [choose one] |
| **Skill runtime** | GitHub Copilot CLI / Claude Code / OpenCode — [choose one or all] |
| **Skill install path** | `~/.agents/skills/[SKILL_NAME]/` |
| **Version control** | Local git only |
| **Distribution** | APM (Agent Package Manager) |

### APM Setup

> **The coding agent MUST check for APM before any build or publish step.**

```bash
# Step 1 — Check if APM is installed
if ! command -v apm >/dev/null 2>&1; then
  echo "APM (Agent Package Manager) is not installed."
  echo "Installing via Homebrew (preferred on macOS)..."

  if command -v brew >/dev/null 2>&1; then
    brew install microsoft/apm/apm
  elif command -v curl >/dev/null 2>&1; then
    curl -sSL https://aka.ms/apm-unix | sh
  elif command -v pip3 >/dev/null 2>&1; then
    pip3 install apm-cli
  else
    echo "ERROR: No supported installer found (brew / curl / pip3)."
    echo "Install manually: https://github.com/microsoft/apm"
    exit 1
  fi
fi

# Step 2 — Verify installation
apm --version || { echo "ERROR: APM installation failed."; exit 1; }
```

### Key Dependencies

```
# List any runtime dependencies the skill itself requires, e.g.:
# gh CLI >= 2.40
# jq >= 1.6
# python3 >= 3.12
# [PACKAGE] >= [VERSION]
```

---

## 4. Skill File Structure

```
skills/[BUNDLE]/[SKILL_NAME]/
├── SKILL.md          ← The runbook executed by the AI agent
└── README.md         ← Human-readable documentation

# APM package manifest (repo root)
apm.yml

# Symlink created at install time (do NOT commit)
~/.agents/skills/[SKILL_NAME]/  → skills/[BUNDLE]/[SKILL_NAME]/
```

### `apm.yml` (repo-root manifest)

```yaml
name: [SKILL_NAME]
version: [SEMVER e.g. 1.0.0]
description: [One-line description matching the SKILL.md frontmatter]
```

### `SKILL.md` frontmatter

```yaml
---
name: [SKILL_NAME]
description: >
  [One-line description. When to invoke this skill.]
license: [LICENSE or "Proprietary"]
compatibility: [e.g. "Requires git and gh CLI."]
metadata:
  author: [AUTHOR]
---
```

---

## 5. Functional Requirements

> Format: **FR-[N]**: [Requirement statement]

- **FR-1:** The system shall check that APM is installed before attempting to build or publish the skill; if absent, the agent shall install it automatically using the first available method: `brew` → `curl` → `pip3`.
- **FR-2:** The system shall validate the skill name matches the pattern `^[a-z][a-z0-9-]*[a-z0-9]$` before creating any files.
- **FR-3:** The system shall create `SKILL.md` with correct YAML frontmatter and a populated "When to Use" section.
- **FR-4:** The system shall create `README.md` documenting triggers, steps, and expected outputs.
- **FR-5:** The system shall create or update `apm.yml` at the repo root with the skill's name, version, and description.
- **FR-6:** [Add skill-specific requirements here]

---

## 6. Acceptance Criteria

### FR-1 — APM pre-flight
- [ ] Given APM is absent and `brew` is available, when the agent runs the pre-flight, then APM is installed via `brew install microsoft/apm/apm` without user intervention.
- [ ] Given APM is absent and only `curl` is available, when the agent runs the pre-flight, then APM is installed via `curl -sSL https://aka.ms/apm-unix | sh`.
- [ ] Given APM is already installed, when the agent runs the pre-flight, then no install step is triggered and `apm --version` succeeds.
- [ ] Given no supported installer exists, when the agent runs the pre-flight, then it prints a clear error with a link to `https://github.com/microsoft/apm` and exits non-zero.

### FR-2 — Skill name validation
- [ ] Given an invalid skill name (e.g. `MySkill`, `my skill`, `-bad`), when the agent validates it, then it rejects with a clear error message before creating any files.
- [ ] Given a valid name (e.g. `my-skill`), when the agent validates it, then it proceeds to file creation.

### FR-3 — SKILL.md creation
- [ ] Given valid inputs, when the agent creates `SKILL.md`, then the file contains correct YAML frontmatter with `name`, `description`, `license`, `compatibility`, and `metadata.author`.
- [ ] Given the skill does not yet exist, when SKILL.md is created, then it includes a populated "When to Use" section.

### FR-5 — APM publish
- [ ] Given APM is installed and `apm.yml` is present, when the agent runs `apm publish`, then the skill is available at `~/.agents/skills/[SKILL_NAME]/`.
- [ ] Given a version bump is required, when the agent updates `apm.yml`, then the `version` field follows semver (`MAJOR.MINOR.PATCH`).

### FR-6 — [Skill-specific AC]
- [ ] Given [context], when [action], then [expected outcome].

---

## 7. Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| **Idempotency** | Running the skill creation steps twice must not corrupt or duplicate files |
| **Atomicity** | If any step fails, no partial files should be left behind |
| **Portability** | Must work on macOS 13+ |
| **Error messages** | All error exits must print a human-readable message and a remediation hint |
| **APM compatibility** | `apm.yml` must conform to the APM manifest schema at `https://github.com/microsoft/apm` |

---

## 8. Build & Publish Steps

> The coding agent must execute these steps in order.

```bash
# 1. Pre-flight: ensure APM is present (see Section 3)
#    [agent runs APM check block above]

# 2. Validate skill name
echo "[SKILL_NAME]" | grep -qE '^[a-z][a-z0-9-]*[a-z0-9]$' || { echo "Invalid skill name"; exit 1; }

# 3. Create skill directory
mkdir -p skills/[BUNDLE]/[SKILL_NAME]

# 4. Write SKILL.md and README.md
#    [agent writes files per Section 4]

# 5. Create/update apm.yml at repo root

# 6. Install skill locally via APM
apm install

# 7. Verify skill is reachable
ls ~/.agents/skills/[SKILL_NAME]/SKILL.md || { echo "Install verification failed"; exit 1; }

# 8. Commit on a feature branch (never push direct to main)
git checkout -b skill/[SKILL_NAME]
git add skills/[BUNDLE]/[SKILL_NAME]/ apm.yml
git commit -m "feat: add [SKILL_NAME] skill

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## 9. Testing

| Attribute | Value |
|-----------|-------|
| **Approach** | Manual invocation in target AI client |
| **Test runner** | `pytest` (for any Python helper scripts) |
| **Run command** | `pytest tests/ -v` |

### Test cases to cover

- [ ] Invoke skill with all trigger phrases; confirm agent executes correct steps
- [ ] APM not installed → agent installs and proceeds
- [ ] APM already installed → no reinstall
- [ ] Skill already exists → agent errors cleanly without overwriting
- [ ] Invalid inputs → agent errors with helpful message

---

## 10. Risks & Constraints

| Risk / Constraint | Impact | Mitigation |
|-------------------|--------|------------|
| APM not in PATH after install | High | Agent verifies with `command -v apm` after install and errors clearly |
| `brew` not available on CI or non-macOS | Medium | Fall through to `curl` or `pip3` installer |
| Skill name collision with existing skill | Medium | Agent checks `~/.agents/skills/[SKILL_NAME]/` before creating |
| `apm.yml` schema changes in future APM versions | Low | Pin APM version in docs; check release notes |
| [PROJECT-SPECIFIC RISK] | [Low/Med/High] | [Mitigation] |

---

## 11. Open Questions

> Remove this section when all questions are resolved.

- [ ] [Question 1]
- [ ] [Question 2]

---

## 12. Out of Scope

- Publishing to a remote APM registry (local install only)
- Automated CI/CD pipeline for skill publishing
- Cross-platform testing beyond macOS

---

*Spec template by Gary Mason — copy and rename to `[skill-name].spec.md` for each new skill.*
