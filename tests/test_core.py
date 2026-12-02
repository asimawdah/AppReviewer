import tempfile
import unittest
from pathlib import Path

from app_reviewer.core import audit_android, audit_project, detect_project


class DetectionTests(unittest.TestCase):
    def test_detects_flutter_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pubspec.yaml").write_text("name: demo")
            (root / "android").mkdir()
            (root / "ios").mkdir()
            result = detect_project(root)
            self.assertIn("flutter", result["frameworks"])
            self.assertEqual(set(result["platforms"]), {"android", "ios"})


class AndroidAuditTests(unittest.TestCase):
    def test_flags_missing_exported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "android/app/src/main/AndroidManifest.xml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application><activity android:name=".Main"><intent-filter><action android:name="android.intent.action.MAIN"/></intent-filter></activity></application></manifest>')
            self.assertIn("ANDROID_EXPORTED_MISSING", {f.id for f in audit_android(root)})

    def test_accepts_explicit_exported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "app/src/main/AndroidManifest.xml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application><activity android:name=".Main" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/></intent-filter></activity></application></manifest>')
            self.assertNotIn("ANDROID_EXPORTED_MISSING", {f.id for f in audit_android(root)})

    def test_reports_invalid_xml(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "android/app/src/main/AndroidManifest.xml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text("<manifest><application>")
            self.assertIn("ANDROID_MANIFEST_INVALID", {f.id for f in audit_android(root)})


class OutputTests(unittest.TestCase):
    def test_includes_limitations(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = audit_project(Path(tmp))
            self.assertEqual(result["tool"], "AppReviewer")
            self.assertTrue(result["limitations"])
            self.assertEqual(result["summary"]["finding_count"], 0)


class ExpandedAuditTests(unittest.TestCase):
    def test_flags_low_android_target_sdk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gradle = root / "android/app/build.gradle"
            gradle.parent.mkdir(parents=True)
            gradle.write_text("android { defaultConfig { targetSdk 35 } }")
            from app_reviewer.core import audit_android
            findings = audit_android(root)
            self.assertIn("GP_TARGET_API_36_2026", {f.id for f in findings})

    def test_flags_debuggable_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "android/app/src/main/AndroidManifest.xml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:debuggable="true"/></manifest>')
            from app_reviewer.core import audit_android
            self.assertIn("ANDROID_DEBUGGABLE_RELEASE", {f.id for f in audit_android(root)})

    def test_invalid_privacy_manifest_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            privacy = root / "ios/Runner/PrivacyInfo.xcprivacy"
            privacy.parent.mkdir(parents=True)
            privacy.write_text("not a plist")
            from app_reviewer.core import audit_ios
            self.assertIn("IOS_PRIVACY_MANIFEST_INVALID", {f.id for f in audit_ios(root)})


if __name__ == "__main__":
    unittest.main()

