# Original goal for sharing an approved house standard

**Historical proposal.** Current deployments must follow [Security and deployment](../../SECURITY.md). Optional external drafting sends aggregate pattern evidence before approval. Redaction can miss private facts. The local MCP server cannot enforce individual SharePoint permissions. Isolate audiences by store and client.

## Original rationale and intended guarantees

Ingestion, learning and anonymisation run inside the firm's own environment. Raw deliverables, versions and review comments never leave it; the only thing that goes to an outside AI tool (Claude, ChatGPT, Copilot) is an export of the house standard, stripped of client facts and approved by a firm admin who sees every rule and exemplar. We chose this over "send excerpts to the firm's approved AI vendor" because it gives a compliance officer one rule they can check: they approve every byte that leaves.

## Consequences

- Client facts never enter the house standard, so nothing learned on one matter can surface in another.
- Exemplar retrieval respects the permissions the firm already has (SharePoint), so a user only sees exemplars from matters they could open.
- Any model that touches raw content, including the anonymiser, parsers and the judge for private benchmarks, must run locally or be one the firm has already approved.
