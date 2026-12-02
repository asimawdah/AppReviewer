"""Optional MCP server exposing AppReviewer to compatible coding agents."""
from __future__ import annotations

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .core import audit_project, detect_project, to_json
from .fixes import set_android_component_exported

mcp = FastMCP("AppReviewer")


@mcp.tool()
def detect(path: str = ".") -> str:
    """Detect mobile frameworks and app targets in a local project directory."""
    root = Path(path).expanduser()
    if not root.is_dir():
        raise ValueError(f"Project directory does not exist: {root}")
    return to_json(detect_project(root))


@mcp.tool()
def audit(path: str = ".", platform: str = "all") -> str:
    """Run local App Store / Google Play static checks. Returns evidence-backed findings."""
    if platform not in {"all", "android", "ios"}:
        raise ValueError("platform must be all, android, or ios")
    root = Path(path).expanduser()
    if not root.is_dir():
        raise ValueError(f"Project directory does not exist: {root}")
    return to_json(audit_project(root, platform))


@mcp.tool()
def validate_release(path: str = ".", platform: str = "all") -> str:
    """Return a release-readiness verdict from implemented checks plus mandatory manual review gates."""
    if platform not in {"all", "android", "ios"}:
        raise ValueError("platform must be all, android, or ios")
    root = Path(path).expanduser()
    if not root.is_dir():
        raise ValueError(f"Project directory does not exist: {root}")
    report = audit_project(root, platform)
    errors = report["summary"]["error"]
    warnings = report["summary"]["warning"]
    report["release_verdict"] = (
        "blocked_by_detected_errors" if errors
        else "no_detected_static_errors_manual_review_required"
    )
    report["manual_review_gates"] = [
        "Verify the live store policies and the app category / regional exceptions.",
        "Confirm privacy disclosures and store Data safety / App Privacy answers match actual app and SDK behavior.",
        "Test account creation, sign-in, account deletion, subscriptions, purchases, ads, and user-generated content flows where present.",
        "Build and test signed release artifacts on supported physical devices.",
        "Complete store listing metadata, screenshots, privacy policy URL, reviewer notes, and demo access where applicable."
    ]
    report["counts"] = {"errors": errors, "warnings": warnings}
    return to_json(report)


@mcp.tool()
def get_rule_catalog(platform: str = "all") -> str:
    """Return the bundled policy rule snapshots with official source URLs and verification dates."""
    if platform not in {"all", "android", "ios"}:
        raise ValueError("platform must be all, android, or ios")
    rules_dir = Path(__file__).resolve().parent / "rules"
    catalog = []
    for filename in ("apple-app-store.json", "google-play.json"):
        with (rules_dir / filename).open("r", encoding="utf-8") as stream:
            pack = json.load(stream)
        if platform == "all" or (platform == "ios" and pack["rule_pack"] == "apple-app-store") or (platform == "android" and pack["rule_pack"] == "google-play"):
            catalog.append(pack)
    return to_json({"rule_packs": catalog, "notice": "Snapshots are not a live feed. Recheck official sources before release."})


@mcp.tool()
def fix_android_exported(
    manifest_path: str,
    component_name: str,
    exported: bool,
    apply: bool = False,
) -> str:
    """Propose or apply one explicit Android exported value. Defaults to dry-run; caller must choose true/false."""
    result = set_android_component_exported(
        Path(manifest_path).expanduser(), component_name, exported, apply=apply
    )
    return to_json(result)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
