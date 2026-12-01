# AppReviewer

Agent-first toolkit to audit, fix, and validate mobile apps before Apple App Store and Google Play submission.

> AppReviewer improves release readiness; it cannot guarantee store approval. Store-console declarations, runtime behavior, legal information, and reviewer access may require human verification.

## First release

- Agent Skill: skills/app-reviewer/SKILL.md
- Python CLI for project detection and static audits.
- Initial Android manifest and iOS privacy checks.
- Machine-readable JSON findings.
- Standard-library unit tests.
- Optional MCP server for agent tool calls (`detect`, `audit`, `validate_release`, `get_rule_catalog`, `fix_android_exported`).
- Versioned Apple and Google rule packs with official source URLs.
- Explicit dry-run-first Android manifest fix operation.

## Install and run

Requires Python 3.10+.

    python -m pip install -e .
    app-reviewer detect .
    app-reviewer audit . --platform all
    app-reviewer audit . --platform all --format json

Install MCP support with `python -m pip install -e ".[mcp]"`, then run `app-reviewer-mcp`.

Without installing, run with python -m app_reviewer.

## Agent prompt

Use AppReviewer to prepare this project for Apple App Store and Google Play. Audit it, safely fix issues, run tests, and report anything requiring my input.

## Current checks

| Platform | Check |
|---|---|
| Android | Components with intent filters declare android:exported |
| Android | Explicit cleartext traffic enablement |
| Android | Release manifest debuggable flag |
| Android | Standard-app target API 36 threshold (effective date 2026-08-31; category exceptions need review) |
| iOS | Permission usage descriptions (heuristic) |
| iOS | Required-reason API privacy manifest review (heuristic) |
| iOS | Privacy manifest plist structure sanity check |

Static analysis is incomplete and may produce false positives or negatives.

## Tests

    python -m unittest discover -s tests -v

See docs/architecture.md and CONTRIBUTING.md.

## Roadmap

- Versioned rules with official source URLs and verification dates.
- Expand safe, reviewable autofixes with explicit preconditions.
- Expand MCP tools and framework-specific analyzers.
- CI and release artifact validation.
- Flutter, React Native, Kotlin, and Swift analyzers.

MIT License.
