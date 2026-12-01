"""Optional MCP server exposing AppReviewer to compatible coding agents."""
from __future__ import annotations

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
