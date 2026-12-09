#!/usr/bin/env python3
"""Check the intentionally simple frontmatter and local links in bundled skills."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
errors = []
for skill in sorted((root / "skills").glob("*/SKILL.md")):
    content = skill.read_text(encoding="utf-8")
    parts = content.split("---", 2)
    if len(parts) != 3 or parts[0]:
        errors.append(f"{skill}: missing frontmatter")
        continue
    fields = dict(line.split(": ", 1) for line in parts[1].strip().splitlines() if ": " in line)
    name = fields.get("name", "")
    if name != skill.parent.name or len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        errors.append(f"{skill}: invalid name")
    if not 1 <= len(fields.get("description", "")) <= 1024:
        errors.append(f"{skill}: invalid description")
    for target in re.findall(r"\]\(([^)]+)\)", content):
        if not target.startswith(("https://", "http://", "#")) and not (skill.parent / target).exists():
            errors.append(f"{skill}: missing reference {target}")
if errors:
    raise SystemExit("\n".join(errors))
print("Validated 3 skill entrypoints and their local references." if len(list((root / "skills").glob("*/SKILL.md"))) == 3 else "Validated skill entrypoints.")
