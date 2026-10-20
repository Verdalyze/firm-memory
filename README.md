# Firm Memory

Open-source tool for M&A consulting firms. It learns a firm's standard and taste from its past deliverables (Word, Excel, PowerPoint), including their version history and review comments, and makes that standard available inside the AI tools the team already uses (Claude, ChatGPT, Copilot, or a self-hosted open model).

Built to run inside the firm's own environment: client deliverables never leave it.

Status: design stage. See [docs/DESIGN.md](docs/DESIGN.md) and [GLOSSARY.md](GLOSSARY.md).

## Step 1: build the public corpus

Board books that banks filed with the SEC (Schedule 13E-3, exhibit (c)) are the public benchmark corpus. Everything is saved under `corpus/`, which git ignores; the decks remain the banks' copyright.

```bash
uv run firm-memory harvest --deals 5   # newest 5 deals with board books; omit --deals for all of 2025-26
uv run firm-memory read --deals 1      # each slide becomes JSON next to its image
```

- `harvest` stays under the SEC's fair-access limit. It identifies itself as `firm-memory-research admin@example.com`; set `SEC_USER_AGENT` to use your own contact.
- `read` runs `claude -p --model haiku` on each slide, using the Claude Code login already on the machine, so no API key is needed. Expect about $0.01 of usage per slide; one deal is often 100–300 slides.
- Both commands skip work already done, so an interrupted run can simply be restarted.
