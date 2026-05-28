# Project Specification: [PROJECT_NAME]

> **Template version:** 1.0  
> **Author:** Gary Mason  
> **Created:** [YYYY-MM-DD]  
> **Status:** `Draft` | `In Progress` | `Complete`

---

## 1. Overview

<!-- One paragraph describing what this project does and why it exists. -->

**Purpose:**  
[Describe the core problem this project solves or the task it automates.]

**Scope:**  
[What is and is not included. Be explicit about boundaries.]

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
| **Language** | Python `[VERSION e.g. 3.12+]` |
| **Package manager** | `pip` / `uv` / `poetry` — [choose one] |
| **Virtual environment** | `venv` / `conda` — [choose one] |
| **Python path / interpreter** | `[e.g. /usr/local/bin/python3]` |
| **Version control** | Local git only |

### Key Dependencies

```
# List top-level third-party packages here, e.g.:
# requests>=2.31
# rich>=13.0
# [PACKAGE]>=[VERSION]
```

---

## 4. Functional Requirements

> Format: **FR-[N]**: [Requirement statement]

- **FR-1:** [The system shall…]
- **FR-2:** [The system shall…]
- **FR-3:** [Add more as needed]

---

## 5. Acceptance Criteria

> Each requirement maps to one or more testable criteria.

### FR-1 — [Short name]
- [ ] Given [context], when [action], then [expected outcome]
- [ ] [Edge case]

### FR-2 — [Short name]
- [ ] Given [context], when [action], then [expected outcome]

---

## 6. Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| **Performance** | [e.g. CLI response under 2s for typical input] |
| **Reliability** | [e.g. handles missing/malformed input gracefully] |
| **Portability** | [e.g. runs on macOS 13+ with Python 3.12+] |
| **Usability** | [e.g. clear CLI help text, human-readable output] |
| **Maintainability** | [e.g. single-file / modular layout — define expected structure] |

---

## 7. Project Structure

```
[project-name]/
├── src/
│   └── [module]/
│       ├── __init__.py
│       └── [main module].py
├── tests/
│   └── test_[module].py
├── requirements.txt
├── README.md
└── [project-name].spec.md   ← this file
```

> Adjust the layout to match the actual design.

---

## 8. Testing

| Attribute | Value |
|-----------|-------|
| **Framework** | `pytest` |
| **Test location** | `tests/` |
| **Run command** | `pytest tests/ -v` |
| **Coverage target** | [e.g. 80% — or "not enforced"] |

### Test cases to cover

- [ ] Happy path: [describe]
- [ ] Edge case: [describe]
- [ ] Error handling: [describe]

---

## 9. Risks & Constraints

| Risk / Constraint | Impact | Mitigation |
|-------------------|--------|------------|
| macOS-specific behaviour (e.g. paths, shell) | Medium | Test on target OS version only; document assumptions |
| Python version mismatch | High | Pin version in README; use `venv` |
| [PROJECT-SPECIFIC RISK] | [Low/Med/High] | [Mitigation] |

---

## 10. Open Questions

> Remove this section when all questions are resolved.

- [ ] [Question 1]
- [ ] [Question 2]

---

## 11. Out of Scope

> Be explicit. This prevents scope creep.

- [Thing this project deliberately does NOT do]
- [Feature deferred to a future version]

---

*Spec template by Gary Mason — copy and rename to `[project-name].spec.md` for each new project.*
