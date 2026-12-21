"""Read-only work instructions for a client's own analyst or agent."""

STAGES = {
    "evidence": "Return a source ledger with page or cell, date, units, population and missing inputs. Keep source wording separate from inference.",
    "analysis": "Return a decision-relevant finding, reproducible calculation and strongest competing explanation. Flag unsupported claims.",
    "design": "Return an exhibit plan with a title, layout, labels, source and assumptions. Follow approved rules first. Make an inventory of the mapped bank page's charts, stage paths, marks, labels and note anchors. Preserve the relationships each shows. Justify any consolidation.",
    "review": "Recalculate from original evidence. Compare the rendered page with the reference for lost context, overlap and legibility. Compare the whole deck for repeated layouts across different questions. Identify lost chart types, series, stage paths and qualifiers. List blocking discrepancies by location.",
}

# A question, a guard against a misleading conclusion, and an optional layout.
TOPICS = {
    "operations": (
        "How did per-unit economics change relative to peers?",
        "Compare like periods and units. Exclude interim observations from full-year CAGR. Separate actual margins from forecast assumptions.",
        "Pair a margin series with clustered peer bars. Label the interim period and show growth beside each group."),
    "counterparties": (
        "Which candidates have strategic fit and financial capacity?",
        "Separate evidence of contact from inferred fit. State leverage, cash and issuance assumptions. A logo cannot establish interest.",
        "Build a tiered product matrix with approved marks, financing components, totals and explicit product status. Distinguish collaborations from owned products."),
    "concentration": (
        "How dependent is revenue on the largest customers?",
        "Check revenue denominators and parent groups. Avoid double counting nested top-five and top-ten shares.",
        "For separate mixes use a labeled doughnut per denominator. Preserve rounded shares. If customer and region shares cover the same base, show possible overlap bounds separately."),
    "pipeline": (
        "How much of the remaining target can the pipeline cover?",
        "Deduplicate opportunities. Separate booked revenue and open pipeline. Show gross and weighted coverage with explicit probability assumptions. Flag a nonpositive remaining target.",
        "Align a stage funnel with the stage table, distinguishing contract value from annual revenue. Label the uncovered amount against the annual target. State whether widths encode quantities."),
    "process": (
        "Where did potential bidders leave the process?",
        "Reconcile unique parties across stages, re-entry and withdrawals. Separate an invitation from a submitted bid and distinguish dates from deadlines.",
        "Use a funnel for attrition with parallel bidder tracks and explicit consortium membership. Use a dated timeline when timing or re-entry is the question."),
}
OPTIONS = {"stage": list(STAGES), "topic": list(TOPICS), "mode": ["house", "enhance"]}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["stage", "topic"],
          "properties": {k: {"type": "string", "enum": v} for k, v in OPTIONS.items()}}


def instructions(args, rules, failed):
    if not args:
        return "Choose a stage and topic from the tool schema."
    if any(k not in OPTIONS or v not in OPTIONS[k] for k, v in args.items()):
        raise ValueError("Invalid work brief option")
    stage = args["stage"]
    question, check, visual = TOPICS[args["topic"]]
    parts = [question, STAGES[stage], check]
    if stage in ("design", "review"):
        approved = rules({})
        if approved == failed:
            return failed
        parts.append(approved)
        if args.get("mode") == "enhance":
            parts.append("Optional visual if consistent with house rules. " + visual)
    return "\n".join(parts)
