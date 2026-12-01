# Contributing

1. Open an issue for significant rules or architecture changes.
2. Add an official source URL and verification date for policy rules.
3. Include fixtures and tests for every new rule.
4. Prefer conservative findings with evidence over noisy pattern matching.
5. Never commit secrets, signing credentials, or private user data.

Run tests with:

    python -m unittest discover -s tests -v
