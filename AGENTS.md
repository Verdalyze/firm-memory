# Deal-based slide work

For every new slide generation or benchmark in this repository, use the [reference-book workflow](docs/reference-book.md). Select the deal and original bank book before drafting. Preserve the bank’s actual wording and page images. Give the generating agent the extracted evidence and compare the rendered output to the mapped bank pages. Document and correct material differences, then rerender and check again. Keep unpublished materials local and private. For this project, the owner has lifted the OpenAI-only restriction. Codex may collaborate with Claude Code. Use the shared local inbox at `.git/research-handoff/` for discussions. Read incoming `claude-NNN.md` notes and write new `codex-NNN.md` notes without overwriting prior messages. Distinguish posted requests from acknowledged work. Preserve model-specific experiment protocols.

Keep historical blind runs reproducible. Never mix their scores with runs where the generator saw the reference. Commit relevant code and documentation in focused local commits. Leave private materials, extracted text and generated deal outputs outside Git.

For slide design, match the reference heading and avoid added running labels or automatic takeaway subtitles. Place benchmark labels directly on the chart. Recover the actual deal logos where the reference uses them. Follow the asset and attribution checks in docs/reference-book.md.

For research sprints and benchmark decisions, use the [Firm Memory research skill](.agents/skills/firm-memory-research/SKILL.md). Separate exploratory iterations from prospective tests. Keep a committed plan and a separate results record for decision experiments.

## Research coordination

When the owner asks to start or continue Firm Memory research, use the project’s `head_of_research` agent to coordinate parallel researchers. Resume the highest-priority open question in [the research queue](docs/research/queue.md) unless the owner has redirected the work. If the custom role is unavailable, give an ordinary subagent the same instructions from `.codex/agents/head-of-research.toml`. Keep one coordinator per active research session. The parent verifies deliverables, updates the queue, handles the shared inbox and commits locally. Continue from results to follow-up tests within the active session. Do not schedule recurring runs.
