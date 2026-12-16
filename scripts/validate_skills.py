"""Validate the repository-local MarketPulse skill pack."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / ".agents" / "skills"
README = ROOT / "README.md"
ROUTING_TESTS = ROOT / "docs" / "SKILL_ROUTING_TESTS.md"

FRONTMATTER_PATTERN = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
FIELD_PATTERN = re.compile(r"^(name|description):\s*(.+?)\s*$", re.MULTILINE)
LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
ROUTING_ROW_PATTERN = re.compile(
    r"^\|\s*(?!Prompt\b)(?!---)(.+?)\s*\|\s*`([^`]+)`\s*\|\s*(.+?)\s*\|$",
    re.MULTILINE,
)
BACKTICK_SKILL_PATTERN = re.compile(r"`([a-z][a-z0-9-]+)`")


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    skill_files = sorted(SKILLS_ROOT.glob("*/SKILL.md"))
    if not skill_files:
        fail(errors, "No repository-local skills found")

    skills: dict[str, Path] = {}
    for skill_file in skill_files:
        text = skill_file.read_text(encoding="utf-8")
        frontmatter = FRONTMATTER_PATTERN.match(text)
        if frontmatter is None:
            fail(errors, f"{skill_file.relative_to(ROOT)} has invalid frontmatter")
            continue

        fields = dict(FIELD_PATTERN.findall(frontmatter.group(1)))
        name = fields.get("name", "").strip('"\'')
        description = fields.get("description", "").strip('"\'')
        if not name or not description:
            fail(errors, f"{skill_file.relative_to(ROOT)} needs name and description")
            continue
        if name != skill_file.parent.name:
            fail(errors, f"{skill_file.relative_to(ROOT)} name does not match its folder")
        if name in skills:
            fail(errors, f"Duplicate skill name: {name}")
        skills[name] = skill_file

        for link in LINK_PATTERN.findall(text):
            if "://" in link or link.startswith("#"):
                continue
            target = (skill_file.parent / link.split("#", 1)[0]).resolve()
            if not target.exists():
                fail(errors, f"Broken link in {skill_file.relative_to(ROOT)}: {link}")

    readme_text = README.read_text(encoding="utf-8")
    for name in skills:
        if f"`{name}`" not in readme_text:
            fail(errors, f"README skill map is missing {name}")

    install_block = readme_text.split("```text", 1)[1].split("```", 1)[0]
    listed_skill_dirs = set(
        re.findall(r"(?:├|└)──\s+([a-z][a-z0-9-]+)/", install_block)
    ) - {"skills"}
    if listed_skill_dirs and listed_skill_dirs != set(skills):
        fail(errors, "README installation tree does not match .agents/skills")

    routing_text = ROUTING_TESTS.read_text(encoding="utf-8")
    routing_rows = ROUTING_ROW_PATTERN.findall(routing_text)
    if len(routing_rows) < 6:
        fail(errors, "Routing scenario table is missing expected scenarios")
    for prompt, primary, additional in routing_rows:
        if primary not in skills:
            fail(errors, f"Routing prompt references missing primary skill {primary}: {prompt}")
        for name in BACKTICK_SKILL_PATTERN.findall(additional):
            if name not in skills:
                fail(errors, f"Routing prompt references missing additional skill {name}: {prompt}")

    router = (SKILLS_ROOT / "ponytail" / "SKILL.md").read_text(encoding="utf-8")
    for name in set(skills) - {"ponytail"}:
        if f"`{name}`" not in router:
            fail(errors, f"Ponytail routing does not reference {name}")

    if re.search(r"next-trading-day reali[sz]ed volatility", router, re.IGNORECASE):
        fail(errors, "Ponytail prematurely fixes the unresolved target as realised volatility")

    if errors:
        print(f"Skill validation failed with {len(errors)} error(s):")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Skill validation passed: {len(skills)} skills, {len(routing_rows)} routing scenarios")
    print("Validated frontmatter, names, links, README coverage, routing references, and target wording")
    return 0


if __name__ == "__main__":
    sys.exit(main())
