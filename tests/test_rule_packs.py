import json
import unittest
from pathlib import Path


class RulePackTests(unittest.TestCase):
    def test_bundled_rule_packs_have_sources_and_verification_dates(self):
        rules_dir = Path(__file__).parents[1] / "app_reviewer" / "rules"
        packs = list(rules_dir.glob("*.json"))
        self.assertGreaterEqual(len(packs), 2)
        for path in packs:
            pack = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(pack["rule_pack"])
            self.assertTrue(pack["rules"])
            for rule in pack["rules"]:
                self.assertTrue(rule["source_url"].startswith("https://"))
                self.assertRegex(rule["verified_date"], r"^\d{4}-\d{2}-\d{2}$")


if __name__ == "__main__":
    unittest.main()
