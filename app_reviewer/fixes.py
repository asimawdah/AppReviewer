"""Explicit, opt-in Android manifest edits. Never infer component exposure."""
from __future__ import annotations

import difflib
import os
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")


def set_android_component_exported(
    manifest_path: Path, component_name: str, exported: bool, *, apply: bool = False
) -> dict:
    path = manifest_path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Manifest not found: {path}")
    original = path.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(original)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid Android manifest XML: {exc}") from exc

    matches = []
    app = root.find("application")
    if app is not None:
        for node in list(app):
            if node.tag in {"activity", "activity-alias", "service", "receiver"}:
                if node.get(ANDROID_NS + "name") == component_name:
                    matches.append(node)
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one matching component; found {len(matches)}")
    component = matches[0]
    if component.find("intent-filter") is None:
        raise ValueError("Component has no intent-filter; refusing this targeted fix.")
    previous = component.get(ANDROID_NS + "exported")
    component.set(ANDROID_NS + "exported", "true" if exported else "false")
    updated = ET.tostring(root, encoding="unicode", xml_declaration=False)
    if original.endswith("\n") and not updated.endswith("\n"):
        updated += "\n"
    diff = "".join(difflib.unified_diff(
        original.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile=str(path), tofile=str(path) + " (proposed)"
    ))
    if apply and updated != original:
        fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                stream.write(updated)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
    return {
        "path": str(path), "component": component_name,
        "previous": previous, "requested": "true" if exported else "false",
        "applied": bool(apply and updated != original),
        "diff": diff,
        "warning": "Choose exported=true only if external apps must launch this component. The tool never decides this for you."
    }
