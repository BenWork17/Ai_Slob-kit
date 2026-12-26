"""Validate repository structure, SKILL.md frontmatter, JSON schemas, and YAML syntax."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ROOT_FILES = ["README.md", "AGENTS.md", "pyproject.toml", ".claude-plugin/plugin.json"]


def parse_frontmatter(md_path: Path) -> dict | None:
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    return yaml.safe_load(parts[1]) or {}


def validate() -> list[str]:
    errors: list[str] = []

    for rel in REQUIRED_ROOT_FILES:
        if not (ROOT / rel).exists():
            errors.append(f"Missing required file: {rel}")

    for jp in (ROOT / "schemas").glob("*.json"):
        try:
            json.loads(jp.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON {jp.relative_to(ROOT)}: {exc}")

    for yp in list((ROOT / "contracts").glob("*.yaml")) + list((ROOT / "skills").rglob("*.yaml")):
        try:
            yaml.safe_load(yp.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid YAML {yp.relative_to(ROOT)}: {exc}")

    skills_dir = ROOT / "skills"
    for skill in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        if (skill / "README.md").exists():
            errors.append(f"{skill.name}: Remove README.md inside skill folder (use SKILL.md/references/).")
        md = skill / "SKILL.md"
        if not md.exists():
            errors.append(f"{skill.name}: Missing SKILL.md")
            continue
        fm = parse_frontmatter(md)
        if not fm:
            errors.append(f"{skill.name}: Missing YAML frontmatter in SKILL.md")
            continue
        if fm.get("name") != skill.name:
            errors.append(f"{skill.name}: frontmatter.name '{fm.get('name')}' != folder '{skill.name}'")
        if not fm.get("description"):
            errors.append(f"{skill.name}: Missing frontmatter.description")

    return errors


def main() -> None:
    errs = validate()
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        sys.exit(1)
    print("[PASS] All repo files, schemas, YAMLs, and SKILL.md frontmatters are valid.")


if __name__ == "__main__":
    main()
