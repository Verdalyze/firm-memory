# Step 6: MCP server and visual library

## Why
An approved house standard only helps once the firm's AI tools can reach it while people work. An MCP server lets Claude, and any MCP client, look up rules, exemplars and visual types on demand, so nobody has to paste a long document into every chat. The visual library tells the model which exhibit to use and how banks build it.

## Goals
- **`firm-memory serve --firm N [--store D] [--library FILE]`** runs a stdio MCP server, written in the stdlib as JSON-RPC 2.0 over newline-delimited stdin and stdout.
  - It implements `initialize`, `notifications/initialized`, `ping`, `tools/list` and `tools/call`. Unknown methods get the JSON-RPC error -32601.
  - It serves **only the latest approved export** (`store/exports/<max n>/`), never drafts or the raw store (ADR 0001). With no export it still starts, and every tool replies that no approved standard exists.
  - It logs to stderr only.
- **Tools:**
  - `house_standard()`: the full approved `standard.md`, plus the export number and approval date from `exports.jsonl`.
  - `rules(query?: str)`: the numbered rules from the Rules section. With a query, only rules containing every query word (case-insensitive).
  - `exemplars(pattern?: str)`: approved exemplars from `exemplars.jsonl`, optionally filtered by a substring of the pattern.
  - `visual_types(query?: str)`: library entries (id, name, purpose, slide and bank counts), filtered like `rules`.
  - `visual_type(id: str)`: one full library entry.
- **`firm-memory library build --root corpus --pack corpus/packs/NAME.md --out FILE`** builds the visual library from the read public board books (training deals only, test-deal CIKs excluded, as in `pack.py`).
  - One entry per slide type seen on 5 or more slides at 2 or more banks.
  - Each entry holds `{id (slug), name, slides, banks, chart_types (top 5), footnote_share, action_title_share, median_words, layouts (up to 3 reader layout descriptions, bank names scrubbed), recipe (the pack's "### N.N <name>" section, when a heading matches the type), source: "public board books"}`.
  - No images, since public slides carry bank branding. Anonymised renders come later.
  - Scrubbing reuses `pack.scrub` and fails if a bank name survives, as `build_pack` does.
- The README gives a Claude Code / Claude Desktop config snippet for the server.

## Non-goals
- Permissions on exemplars (they only become relevant with SharePoint in step 7), partner layers, HTTP transport and MCP resources or prompts.
- A model call in the library build.

## Anti-goals
- Serving anything that has not been approved: drafts, edits.jsonl, comments or deliverables.
- Any network listener.
- The library or a server answer containing a bank name.

## Left to the builder
Pagination (none needed), how the query matches, and the protocolVersion string (echo the client's requested version if it is a known one, otherwise use "2025-06-18").
