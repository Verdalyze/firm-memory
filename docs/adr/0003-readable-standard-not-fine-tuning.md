# The standard is readable rules plus an MCP server, not a fine-tuned model

The house standard is stored as readable rules with exemplars. It is exported as a Claude Skill, ChatGPT and Copilot instructions, and an MCP server for live lookups (exemplars, visual suggestions). We rejected fine-tuning because a fine-tuned model cannot be reviewed before export (see ADR 0001), is costly to update as taste shifts, and locks firms to one model.
