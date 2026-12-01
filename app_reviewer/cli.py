"""Command-line interface for AppReviewer."""
import argparse
from pathlib import Path
import sys

from .core import audit_project, detect_project, to_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app-reviewer", description="Audit mobile app store readiness.")
    commands = parser.add_subparsers(dest="command", required=True)
    detect = commands.add_parser("detect", help="Detect frameworks and target platforms.")
    detect.add_argument("path", nargs="?", default=".")
    audit = commands.add_parser("audit", help="Run static app store readiness checks.")
    audit.add_argument("path", nargs="?", default=".")
    audit.add_argument("--platform", choices=("all", "android", "ios"), default="all")
    audit.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        parser.error(f"project path is not a directory: {root}")
    if args.command == "detect":
        print(to_json(detect_project(root)))
        return 0
    result = audit_project(root, args.platform)
    if args.format == "json":
        print(to_json(result))
    else:
        summary = result["summary"]
        print(f"AppReviewer {result['version']} — {result['project']['root']}")
        print(f"Findings: {summary['finding_count']} (errors: {summary['error']}, warnings: {summary['warning']})")
        for item in result["findings"]:
            print(f"\n[{item['severity'].upper()}] {item['id']}: {item['title']}")
            print(f"  {item['message']}\n  Evidence: {item['evidence']}\n  Next step: {item['recommendation']}")
        if not result["findings"]:
            print("No findings from the currently implemented static checks.")
        print("\nAutomated checks do not guarantee store approval.")
    return 1 if result["summary"]["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
