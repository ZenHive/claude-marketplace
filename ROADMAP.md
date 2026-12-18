# zenhive marketplace — Roadmap

**Task tracking:** This file is rendered by `rmap` from `roadmap/tasks.toml`. Don't hand-edit the task tables inside `<!-- TASKS:BEGIN -->` / `<!-- TASKS:END -->` marker pairs — they're regenerated on every `rmap render`. Edit `roadmap/tasks.toml` or use `rmap status` / `rmap mark` / `rmap new`, then `rmap render`. Prose outside the marker pairs is byte-preserved.

## Milestones

<!-- MILESTONES:BEGIN -->
### v0_1 — zenhive cutover

- **target_version:** 0.1.0
- **status:** ✅ done
- **hypothesis:** Proves the deltahedge→zenhive rename + concern-split lands cleanly: all plugins resolve, includes→skills sync works from the new repo, and the old marketplace is fully unregistered.
- **pinned tasks:** 0/0 done
<!-- MILESTONES:END -->

## Phase 1 — Migration & cutover (deltahedge → zenhive)

<!-- TASKS:BEGIN phase=1 -->
> 0 tasks. See [CHANGELOG.md](CHANGELOG.md#phase-1-migration-cutover-deltahedge-zenhive).
<!-- TASKS:END -->

## Phase 2 — Maintenance & new plugins

<!-- TASKS:BEGIN phase=2 -->
| Task | Status | Notes |
|------|--------|-------|
| Task 1 | ✅ | 🎁 **skill-ref-hygiene** · Sweep bare `staged-review` plugin-name and path references after staged-review→review rename [D:3/B:4/U:5 → Eff:1.5?] 🚀 |
| Task 2 | ✅ | 🎁 **stack-hygiene** · Add ecosystem-detecting dependency-advisory SessionStart hook (stack-wide, one shared plugin) [D:4/B:6/U:6 → Eff:1.5?] 🚀 |
| Task 3 | ✅ | 🎁 **new-skills** · Register himalaya.md as auto-synced skill [D:2/B:6/U:7 → Eff:3.25?] 🎯 |
| Task 4 | ✅ | 🎁 **phxagents-adoption** · Document phxagents.dev as the recommended upstream Phoenix/Elixir runtime+domain layer (don't fork/vendor) [D:4/B:5/U:4 → Eff:1.12?] 📋 |
| Task 5 | ✅ | 🎁 **phxagents-adoption** · Retire the thin `phoenix` plugin (phxagents covers Phoenix/LiveView far deeper) [D:3/B:4/U:5 → Eff:1.5?] 🚀 |
| Task 6 | ✅ | 🎁 **phxagents-adoption** · Slim the `elixir` plugin core to what phxagents does NOT cover [D:3/B:4/U:6 → Eff:1.67?] 🚀 |
| Task 7 | ✅ | 🎁 **phxagents-adoption** · Spike: evaluate phxagents' Iron-Laws + agent model-tiering patterns for our hooks (concept only) [D:3/B:4/U:7 → Eff:1.83?] 🚀 |
| Task 8 | ✅ | 🎁 **phxagents-adoption** · Catalog zenhive's existing hard-enforced hook rules as a named/numbered registry [D:3/B:4/U:5 → Eff:1.5?] 🚀 |
| Task 9 | ✅ | 🎁 **skill-ref-hygiene** · Sweep stale `@deltahedge` marketplace-name refs in plugin README install blocks [D:2/B:3/U:4 → Eff:1.75?] 🚀 |
| Task 10 | 🔄 | 🎁 **stack-hygiene** · Enable dep-audit@zenhive across the seven onchain-stack repos [D:3/B:5/U:6 → Eff:1.83?] 🚀 |
| Task 11 | ⬜ | 🎁 **stack-hygiene** · pre-commit-unified: resolve the mix project from the staged files, not only from cwd / a leading `cd` [D:4/B:7/U:6 → Eff:1.62?] 🚀 |
| Task 12 | ⬜ | 🎁 **stack-hygiene** · sync-agents-md.sh: publish-exposure guard misfires on a one-line `files:` / `extras:` list [D:2/B:6/U:6 → Eff:3.0?] 🎯 |
| Task 13 | ⬜ | 🎁 **stack-hygiene** · sync-agents-md.sh: refuse to regress AGENTS.md when rendered on a host with stale includes [D:3/B:4/U:3 → Eff:1.17?] 📋 |
| Task 14 | ⬜ | 🎁 **skill-ref-hygiene** · Audit includes: move repo and package knowledge into the repos that own it [D:5/B:7/U:5 → Eff:1.2?] 📋 |
| Task 15 | ⬜ | 🎁 **stack-hygiene** · dep-audit: run cargo audit per native/*/ crate, separate audit failure from advisory [D:3/B:5/U:4 → Eff:1.5] 🚀 |
| Task 16 | ⬜ | 🎁 **stack-hygiene** · harness check-target-behind-origin: don't go silent without GNU timeout (macOS) [D:2/B:4/U:3 → Eff:1.75] 🚀 |
| Task 17 | ⬜ | 🎁 **stack-hygiene** · prefer-test-json / prefer-dialyzer-json: stop auto-allowing compound commands [D:3/B:6/U:5 → Eff:1.83] 🚀 |
| Task 18 | ⬜ | 🎁 **stack-hygiene** · Idea: Stop hook that lists what a session leaves open (close-out check) [D:4/B:5/U:5 → Eff:1.25] 📋 |
| Task 19 | ✅ | 🎁 **stack-hygiene** · Return silently for inactive Elixir hooks in Codex [D:1/B:4/U:4 → Eff:4.0] 🎯 |
| Task 20 | ⬜ | 🎁 **stack-hygiene** · Detect package-shipped agent skills and usage rules in the include drift check [D:2/B:3/U:3 → Eff:1.5] 🚀 |
| Task 21 | ⬜ | 🎁 **stack-hygiene** · Let MH-1 allow frontmatter-only edits to synced SKILL.md files [D:1/B:2/U:3 → Eff:2.5] 🎯 |
<!-- TASKS:END -->
