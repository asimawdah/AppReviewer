# Architecture

AppReviewer shares one compliance engine across simple agent-facing interfaces.

    AI Agent
      └── Agent Skill (workflow, interpretation, safe edits)
            ├── CLI (deterministic local checks; JSON output)
            └── MCP Server (optional mcp extra)
                  └── Versioned rule packs

## Current modules

- app_reviewer/core.py: project detection and static platform checks.
- app_reviewer/cli.py: CLI entry point.
- app_reviewer/mcp_server.py: optional MCP tools for detect, audit, and explicit Android exported edits.
- app_reviewer/fixes.py: dry-run-first, explicitly parameterized manifest edit.
- rules/: source-linked Apple and Google policy snapshots.
- skills/app-reviewer/SKILL.md: agent workflow and safety contract.
- tests/: standard-library unit tests.

## Rule schema direction

Each rule should include a stable ID, platform, severity, explanation, evidence, recommendation, confidence, and autofix capability. Future rule packs must include supported OS / SDK versions, requirement type (policy, technical requirement, recommendation), official source URL, last-verified date, and deterministic fixtures.

## Safety

The engine reports evidence; the agent decides whether a change is safe. Never infer privacy declarations from incomplete scans or invent store questionnaire answers. Approval remains a decision made by Apple or Google.


## MCP setup

Install with `pip install -e ".[mcp]"` and start using `app-reviewer-mcp`. The server exposes `detect`, `audit`, and `fix_android_exported`. The fix tool defaults to dry-run and requires the caller to provide the exact component name and exported boolean. The agent must review the diff and validate the result.

## Policy rule packs

Rule packs in `rules/` record source URLs and verification dates. They are curated snapshots, not a live policy feed. Re-verify official sources before every release; category-specific platform exceptions must be considered.
