---
name: build-skills
description: Create, update, validate, and maintain the MarketPulse repository-local agent skill system. Use when adding skills, changing routing rules, fixing skill conflicts, or auditing the skill pack.
---

# Build Skills

## Mission

Maintain a small, composable, accurate skill system that improves MarketPulse work without creating redundant or contradictory instructions.

## Design principles

1. Each skill has one clear responsibility.
2. The description states when to trigger and what it does.
3. The `SKILL.md` is actionable, not merely descriptive.
4. Shared project invariants belong in `ponytail` or a linked canonical project document, not copied inconsistently everywhere.
5. Specialist skills may repeat critical safety invariants when omission would create a serious risk.
6. Avoid rigid query counts, arbitrary score thresholds, and tool assumptions unless justified by a tested requirement.
7. Skills must not claim the host can access tools or files it cannot access.
8. Keep supporting references close to the skill that uses them.

## Build workflow

1. Inspect all current skills and project documentation.
2. Identify the capability gap and whether an existing skill should be extended.
3. Define name, trigger description, mission, workflow, inputs, outputs, and stop conditions.
4. Check overlap with existing skills and specify routing precedence.
5. Write the complete skill folder and any referenced files.
6. Validate frontmatter, folder/name consistency, links, examples, and terminology.
7. Run scenario-based routing tests:
   - data-provider feasibility question
   - leakage/debugging incident
   - model evaluation review
   - documentation-only request
   - parallel implementation request
   - skill-maintenance request
8. Remove unsupported tool assumptions and duplicated policy.
9. Update the skill index and changelog.
10. Report what changed and what was actually tested.

## Validation checklist

- [ ] Every skill has a `SKILL.md`.
- [ ] Frontmatter contains `name` and `description`.
- [ ] Folder name matches `name`.
- [ ] Description is specific enough for routing.
- [ ] Trigger conditions are neither too broad nor too narrow.
- [ ] Referenced files exist.
- [ ] No broken relative links.
- [ ] No conflicting definitions of target, cutoff, or metrics.
- [ ] No invented tools, commands, or capabilities.
- [ ] Example tasks route to the intended skill.
- [ ] README index matches the actual directory tree.

## Change policy

Prefer small changes. When changing a project invariant, update the canonical specification and the relevant skill references together. Record the reason and migration implications.
