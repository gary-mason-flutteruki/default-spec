# Project Readme

## 🚀 Overview

This repository implements a [Brief high-level description of the system's purpose, e.g., "cross-platform application using Flutter and CDK"] architecture. The core structure revolves around separating the presentation layer from the domain logic and infrastructure definitions.

## 🏛️ High-Level Architecture

The application is structured around three primary layers:

*   **Presentation Layer (UI):**
    Located primarily in the `lib/` directory. This layer handles user interaction and rendering, utilizing state management patterns to react to changes in the business logic. Key components are found in `lib/screens/` and widget files within those directories.
*   **Business Logic (Domain):**
    The core application logic resides in the domain layer, typically defined by packages within `lib/core/`. This layer contains entities, use cases, and domain services that encapsulate business rules independent of UI implementation details.
*   **Infrastructure & Platform (CDK/AWS):**
    Infrastructure as Code (IaC) definitions are stored under a dedicated directory (e.g., `cdk/`). This section defines the cloud resources (like VPCs, databases, and deployment pipelines) using CDK constructs. The dependency on AWS is managed via configuration files found in `config/`.

## ⚙️ Development Workflow

Adhering to the Flutter Global standards:

*   **Branching Strategy**: All development must occur on a feature branch originating from `main`. Merging is handled via Pull Requests (`open-pr` skill or standard Git flow).
*   **Build Commands**:
    *   **Build**: `./build.sh`
    *   **Linting**: `./scripts/lint.sh`
    *   **Unit Tests**: `./scripts/test_unit.sh`
    *   **Integration Tests**: `./scripts/test_integration.sh`

## 🔧 Key Development Notes

*   **Configuration Management**: Application settings and environment variables are managed via files in the `config/` directory. Infrastructure configuration leverages AWS-specific config imports to manage tenant-specific settings.
*   **Dependencies**: External dependencies are managed via package management tools (e.g., `pubspec.yaml`) located in the root, which must be kept up-to-date to ensure compatibility with the Flutter Global ecosystem standards.

---
*Detailed implementation logic for specific components can be found by exploring the code structure.*