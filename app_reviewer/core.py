"""Project detection and conservative static compliance checks."""
from __future__ import annotations

import json
import plistlib
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


@dataclass
class Finding:
    id: str
    platform: str
    severity: str
    title: str
    message: str
    evidence: str
    recommendation: str
    confidence: str = "high"
    autofixable: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def detect_project(root: Path) -> dict:
    root = root.resolve()
    package_json = root / "package.json"
    package_text = package_json.read_text(encoding="utf-8", errors="ignore") if package_json.is_file() else ""
    flutter = (root / "pubspec.yaml").is_file()
    react_native = "react-native" in package_text
    android = (root / "android").is_dir() or (root / "app/src/main/AndroidManifest.xml").is_file()
    ios = (root / "ios").is_dir() or (root / "Runner.xcodeproj").is_dir()
    frameworks = []
    if flutter:
        frameworks.append("flutter")
    if react_native:
        frameworks.append("react-native")
    if android and not frameworks:
        frameworks.append("native-android")
    if ios and not frameworks:
        frameworks.append("native-ios")
    platforms = (["android"] if android else []) + (["ios"] if ios else [])
    return {"root": str(root), "frameworks": frameworks, "platforms": platforms}


def _android_target_sdk(root: Path) -> list[Finding]:
    findings = []
    gradle_files = [root / "android/app/build.gradle", root / "android/app/build.gradle.kts",
                    root / "app/build.gradle", root / "app/build.gradle.kts"]
    found = False
    for gradle in (p for p in gradle_files if p.is_file()):
        text = gradle.read_text(encoding="utf-8", errors="ignore")
        match = re.search(r"\btargetSdk(?:Version)?\s*(?:=\s*)?(?:\(?\s*)(\d+)", text)
        if match:
            found = True
            value = int(match.group(1))
            if value < 36:
                findings.append(Finding("GP_TARGET_API_36_2026", "android", "error",
                    "Target API is below Google Play's current standard-app submission threshold",
                    f"Detected targetSdk {value}; standard mobile app submissions from 2026-08-31 require API 36 or higher.",
                    f"{gradle}: targetSdk {value}",
                    "Review the Android 16/API 36 behavior changes and update targetSdk only after migration and device testing. TV, Wear OS, Automotive and XR have separate thresholds.",
                    confidence="high"))
        elif "targetSdk" in text or "targetSdkVersion" in text:
            findings.append(Finding("ANDROID_TARGET_SDK_UNRESOLVED", "android", "warning",
                "Target SDK is configured indirectly",
                "A targetSdk setting exists but could not be resolved as a numeric literal.",
                str(gradle),
                "Resolve the Gradle variable or convention plugin and verify the effective target SDK from the release variant.",
                confidence="medium"))
    if not found and not any(f.id == "ANDROID_TARGET_SDK_UNRESOLVED" for f in findings):
        if any(p.is_file() for p in gradle_files):
            findings.append(Finding("ANDROID_TARGET_SDK_NOT_DETECTED", "android", "warning",
                "Target SDK could not be determined",
                "No numeric targetSdk value was found in the common app Gradle files.",
                ", ".join(str(p) for p in gradle_files if p.is_file()),
                "Inspect Gradle convention plugins, version catalogs, and release variant configuration; verify the effective target API level.",
                confidence="low"))
    return findings


def audit_android(root: Path) -> list[Finding]:
    findings = _android_target_sdk(root)
    paths = [root / "android/app/src/main/AndroidManifest.xml", root / "app/src/main/AndroidManifest.xml"]
    for manifest in (p for p in paths if p.is_file()):
        try:
            app = ET.parse(manifest).getroot().find("application")
        except (ET.ParseError, OSError) as exc:
            findings.append(Finding("ANDROID_MANIFEST_INVALID", "android", "error",
                "Android manifest cannot be parsed", str(exc), str(manifest),
                "Fix the XML syntax before building the Android app."))
            continue
        if app is None:
            continue
        for component in list(app):
            if component.tag not in {"activity", "activity-alias", "service", "receiver"}:
                continue
            if component.find("intent-filter") is not None and component.get(ANDROID_NS + "exported") is None:
                name = component.get(ANDROID_NS + "name", "<unnamed>")
                findings.append(Finding("ANDROID_EXPORTED_MISSING", "android", "error",
                    "Component with intent-filter is missing android:exported",
                    f"{component.tag} {name} has an intent-filter but no explicit exported value.",
                    f"{manifest}: {component.tag} {name}",
                    "Set android:exported explicitly. Use true only for components intended to be launched by other apps; otherwise use false. Confirm the intended entry points before editing."))
        if app.get(ANDROID_NS + "debuggable", "").lower() == "true":
            findings.append(Finding("ANDROID_DEBUGGABLE_RELEASE", "android", "error",
                "Application explicitly enables debugging",
                "The manifest sets android:debuggable=true.",
                f"{manifest}: android:debuggable=true",
                "Remove the explicit debuggable flag from release configuration and verify the merged release manifest."))
        if app.get(ANDROID_NS + "usesCleartextTraffic", "").lower() == "true":
            findings.append(Finding("ANDROID_CLEARTEXT_TRAFFIC", "android", "warning",
                "Cleartext network traffic is enabled",
                "The manifest explicitly permits HTTP traffic for the application.",
                f"{manifest}: android:usesCleartextTraffic=true",
                "Prefer HTTPS. If HTTP is required, scope exceptions to specific hosts with a network security configuration."))
    return findings


IOS_PERMISSION_MARKERS = {
    "NSCameraUsageDescription": (r"AVCaptureDevice|UIImagePickerController", "camera"),
    "NSMicrophoneUsageDescription": (r"AVAudioRecorder|AVAudioSession", "microphone"),
    "NSLocationWhenInUseUsageDescription": (r"CLLocationManager|requestWhenInUseAuthorization", "location"),
    "NSPhotoLibraryUsageDescription": (r"PHPhotoLibrary|PHPickerViewController", "photo library"),
    "NSContactsUsageDescription": (r"CNContactStore", "contacts"),
}


def _read_plist(path: Path) -> dict:
    try:
        with path.open("rb") as stream:
            value = plistlib.load(stream)
        return value if isinstance(value, dict) else {}
    except (OSError, plistlib.InvalidFileException, ValueError):
        return {}


def audit_ios(root: Path) -> list[Finding]:
    findings = []
    ios_root = root / "ios" if (root / "ios").is_dir() else root
    plist_paths = list(ios_root.glob("**/Info.plist"))
    source_files = []
    for folder in (root / "ios", root / "lib", root / "src"):
        if folder.exists():
            source_files.extend(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in {".swift", ".m", ".mm", ".h", ".dart"})
    source = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in source_files[:500])
    for key, (pattern, capability) in IOS_PERMISSION_MARKERS.items():
        if re.search(pattern, source) and not any(key in _read_plist(path) for path in plist_paths):
            findings.append(Finding(f"IOS_{key.upper()}", "ios", "warning",
                f"Review {capability} usage description",
                f"Source contains a {capability}-related API marker, but no scanned Info.plist declares {key}. This heuristic may not reflect runtime permission use.",
                f"Matched source pattern: {pattern}",
                f"Verify whether the app requests {capability} access. If it does, add a clear {key} value to the correct target Info.plist; otherwise confirm the code path is unused.",
                confidence="medium"))
    privacy_manifests = list(ios_root.glob("**/PrivacyInfo.xcprivacy"))
    for privacy_path in privacy_manifests:
        try:
            with privacy_path.open("rb") as stream:
                manifest_data = plistlib.load(stream)
            if not isinstance(manifest_data, dict):
                raise ValueError("Top-level privacy manifest must be a dictionary")
            accessed = manifest_data.get("NSPrivacyAccessedAPITypes", [])
            collected = manifest_data.get("NSPrivacyCollectedDataTypes", [])
            if not isinstance(accessed, list) or not isinstance(collected, list):
                raise ValueError("Privacy manifest API and collected-data declarations must be arrays")
            for entry in accessed:
                if (not isinstance(entry, dict)
                        or not isinstance(entry.get("NSPrivacyAccessedAPIType"), str)
                        or not isinstance(entry.get("NSPrivacyAccessedAPITypeReasons"), list)):
                    raise ValueError("Invalid NSPrivacyAccessedAPITypes entry structure")
            for entry in collected:
                if (not isinstance(entry, dict)
                        or not isinstance(entry.get("NSPrivacyCollectedDataType"), str)):
                    raise ValueError("Invalid NSPrivacyCollectedDataTypes entry structure")
        except (OSError, plistlib.InvalidFileException, ValueError, TypeError) as exc:
            findings.append(Finding("IOS_PRIVACY_MANIFEST_INVALID", "ios", "error",
                "Privacy manifest is invalid or malformed", str(exc), str(privacy_path),
                "Correct the plist structure and validate every key and enum against Apple's current privacy manifest schema."))
    markers = {"UserDefaults": r"UserDefaults\s*\.", "file timestamp": r"contentModificationDateKey|creationDateKey"}
    for label, pattern in markers.items():
        if re.search(pattern, source) and not privacy_manifests:
            findings.append(Finding("IOS_PRIVACY_MANIFEST_REVIEW", "ios", "warning",
                "Review required-reason API privacy manifest",
                f"Source contains a possible {label} API usage and no PrivacyInfo.xcprivacy was found. This is not proof that a manifest is required.",
                f"Matched source pattern: {pattern}",
                "Check Apple's current required-reason API list and included SDKs. If applicable, add an accurate PrivacyInfo.xcprivacy with approved reasons.",
                confidence="low"))
            break
    return findings


def audit_project(root: Path, platform: str = "all") -> dict:
    root = root.resolve()
    detected = detect_project(root)
    selected = set(detected["platforms"] if platform == "all" else [platform])
    findings = []
    if "android" in selected:
        findings.extend(audit_android(root))
    if "ios" in selected:
        findings.extend(audit_ios(root))
    severity_order = {"error": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda f: (severity_order.get(f.severity, 3), f.id))
    counts = {level: sum(f.severity == level for f in findings) for level in ("error", "warning", "info")}
    return {
        "tool": "AppReviewer", "version": "0.1.0", "project": detected,
        "summary": {"finding_count": len(findings), **counts, "status": "needs_review" if findings else "no_static_findings"},
        "findings": [f.to_dict() for f in findings],
        "limitations": [
            "Static checks are incomplete and may produce false positives or false negatives.",
            "No automated result guarantees App Store or Google Play approval.",
            "Store declarations, metadata, runtime behavior, account deletion, and reviewer access may require manual verification."
        ]
    }


def to_json(value: dict) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False)
