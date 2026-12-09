# Contributing

Useful contributions include anonymized export edge cases, better diagnostics with supporting evidence, input conversions, tests and clearer skill instructions.

Before proposing a new skill, describe the actual user task and why an existing skill cannot cover it. Prefer a small reproducible improvement over a large prompt collection.

For a bug report, provide the Python version, command, error and a minimal synthetic CSV. Remove private queries, property names, customer URLs, credentials and identifiers. Do not upload raw client exports without permission.

Run before submitting:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_skills.py
```

For diagnostic changes, include a case that demonstrates the new behavior and any uncertainty the report should preserve. Avoid treating before/after correlation as causation. For skill changes, use realistic prompts and record the agent host/model, inputs, outcome and unsupported claims; calculator tests alone are insufficient.

Contributions are licensed under this repository's MIT License.
