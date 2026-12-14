#!/usr/bin/env python3
"""Repository-specific structural smoke check, not a behavioral evaluator."""
from pathlib import Path
import json, re, sys

ROOT = Path(__file__).resolve().parents[1]
errors = []
skills = sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^\d{2}-", p.name))
if len(skills) != 24:
    errors.append(f"Expected 24 skill directories, found {len(skills)}")
ids = set()
for p in skills:
    try:
        s = (p / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"\A---\s*\n(.*?)\n---\s*\n", s, re.S)
        if not m:
            raise ValueError("missing frontmatter")
        name = re.search(r"^name:\s*(\S+)\s*$", m.group(1), re.M)
        desc = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
        if not name or name.group(1) != p.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p.name) or len(p.name) > 64:
            raise ValueError("name/directory mismatch or invalid name")
        if not desc or not 1 <= len(desc.group(1).strip()) <= 1024:
            raise ValueError("invalid description")
        if len(s.splitlines()) > 500:
            raise ValueError("SKILL.md exceeds 500 lines (repo policy)")
        if not (p / "agents/openai.yaml").is_file():
            raise ValueError("missing agent metadata")
        cases = json.loads((p / "references/test-cases.json").read_text(encoding="utf-8"))
        if len(cases) != 10:
            raise ValueError("expected 10 cases")
        for c in cases:
            if not all(c.get(k) for k in ("id", "scenario", "expected")) or c.get("status") != "not_run":
                raise ValueError("invalid test definition")
            if c["id"] in ids:
                raise ValueError("duplicate case id")
            ids.add(c["id"])
    except (OSError, ValueError, TypeError, KeyError) as e:
        errors.append(f"{p.name}: {e}")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
for p in skills:
    if f"./{p.name}/SKILL.md" not in readme:
        errors.append(f"README missing {p.name}")
if len(ids) != 240:
    errors.append(f"Expected 240 unique cases; found {len(ids)}")
if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print(f"Structural smoke check passed: {len(skills)} skills, {len(ids)} test definitions; behavior NOT tested.")
