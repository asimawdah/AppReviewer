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


if __name__ == "__main__":
    unittest.main()
