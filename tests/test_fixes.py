import tempfile
import unittest
from pathlib import Path

from app_reviewer.fixes import set_android_component_exported


MANIFEST = '''<manifest xmlns:android="http://schemas.android.com/apk/res/android">
  <application>
    <activity android:name=".MainActivity">
      <intent-filter><action android:name="android.intent.action.MAIN"/></intent-filter>
    </activity>
  </application>
</manifest>
'''


class AndroidFixTests(unittest.TestCase):
    def test_dry_run_does_not_modify_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AndroidManifest.xml"
            path.write_text(MANIFEST)
            result = set_android_component_exported(path, ".MainActivity", True)
            self.assertFalse(result["applied"])
            self.assertIn('android:exported="true"', result["diff"])
            self.assertEqual(path.read_text(), MANIFEST)

    def test_apply_requires_explicit_value_and_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AndroidManifest.xml"
            path.write_text(MANIFEST)
            result = set_android_component_exported(path, ".MainActivity", False, apply=True)
            self.assertTrue(result["applied"])
            self.assertIn('android:exported="false"', path.read_text())

    def test_refuses_ambiguous_component(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AndroidManifest.xml"
            path.write_text(MANIFEST + MANIFEST)
            with self.assertRaises(ValueError):
                set_android_component_exported(path, ".MainActivity", False, apply=True)

    def test_refuses_component_without_intent_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AndroidManifest.xml"
            path.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application><service android:name=".Worker"/></application></manifest>')
            with self.assertRaises(ValueError):
                set_android_component_exported(path, ".Worker", False, apply=True)


if __name__ == "__main__":
    unittest.main()
