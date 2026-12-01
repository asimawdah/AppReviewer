# AppReviewer

Agent-first toolkit to audit, fix, and validate mobile apps before Apple App Store and Google Play submission.

> AppReviewer improves release readiness; it cannot guarantee store approval. Store-console declarations, runtime behavior, legal information, and reviewer access may require human verification.

## First release

- Agent Skill: skills/app-reviewer/SKILL.md
- Python CLI for project detection and static audits.
- Initial Android manifest and iOS privacy checks.
- Machine-readable JSON findings.
- Standard-library unit tests.

## Install and run

Requires Python 3.10+.

    python -m pip install -e .
    app-reviewer detect .
    app-reviewer audit . --platform all
    app-reviewer audit . --platform all --format json

Without installing, run with python -m app_reviewer.

## Agent prompt

Use AppReviewer to prepare this project for Apple App Store and Google Play. Audit it, safely fix issues, run tests, and report anything requiring my input.

## Current checks

| Platform | Check |
|---|---|
| Android | Components with intent filters declare android:exported |
| Android | Explicit cleartext traffic enablement |
| iOS | Permission usage descriptions (heuristic) |
| iOS | Required-reason API privacy manifest review (heuristic) |

Static analysis is incomplete and may produce false positives or negatives.

## Tests

    python -m unittest discover -s tests -v

See docs/architecture.md and CONTRIBUTING.md.

## Roadmap

- Versioned rules with official source URLs and verification dates.
- Safe, reviewable autofixes.
- MCP server adapter over the same engine.
- CI and release artifact validation.
- Flutter, React Native, Kotlin, and Swift analyzers.

MIT License.
