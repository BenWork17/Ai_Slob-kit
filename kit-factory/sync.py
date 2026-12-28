"""Sync skills from one source of truth to Claude Code, Codex, and Antigravity."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"

TARGETS = {
    "project": [
        Path(".claude/skills"),
        Path(".codex/skills"),
        Path(".agents/skills"),
    ],
    "global": [
        Path.home() / ".claude/skills",
        Path.home() / ".codex/skills",
        Path.home() / ".gemini/config/skills",
    ],
}

SYNC_IGNORE_PATTERNS = (
    "evals",
    "__pycache__",
    "*.bak",
    "*.pyc",
    ".pytest_cache",
    ".DS_Store",
    "Thumbs.db",
)


def sync_skills(scope: str, target_root: Path, dry_run: bool = False) -> list[str]:
    skills = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").exists())
    ignore = shutil.ignore_patterns(*SYNC_IGNORE_PATTERNS)
    actions: list[str] = []
    for rel_dest in TARGETS[scope]:
        dest_base = rel_dest if scope == "global" else (target_root / rel_dest)
        for skill in skills:
            dest = dest_base / skill.name
            actions.append(f"{skill.name} -> {dest}")
            if not dry_run:
                if dest.exists():
                    shutil.rmtree(dest)
                dest_base.mkdir(parents=True, exist_ok=True)
                shutil.copytree(skill, dest, ignore=ignore)
    return actions


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync anti-slop-kit skills to 3 AI tools.")
    parser.add_argument("--scope", choices=["project", "global"], default="project")
    parser.add_argument("--target", default=".")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    actions = sync_skills(args.scope, Path(args.target).resolve(), args.dry_run)
    prefix = "[DRY-RUN] " if args.dry_run else ""
    for line in actions:
        print(f"{prefix}{line}")
    print(f"Total synced entries: {len(actions)}")


if __name__ == "__main__":
    main()
