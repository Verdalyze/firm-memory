"""Read-only work instructions for a client's own analyst or agent."""

STAGES = {
    "evidence": "Return a source ledger with page or cell, date, units, population and missing inputs. Keep source wording separate from inference.",
    "analysis": "Return a decision-relevant finding, reproducible calculation and strongest competing explanation. Flag unsupported claims.",
    "design": "Return an exhibit plan with a title, layout, labels, source and assumptions. Follow approved rules first. Make an inventory of the mapped bank page's charts, stage paths, marks, labels and note anchors. Preserve the relationships each shows. Justify any consolidation.",
    "review": "Recalculate from original evidence. Compare the rendered page with the reference for lost context, overlap and legibility. Compare the whole deck for repeated layouts across different questions. Identify lost chart types, series, stage paths and qualifiers. List blocking discrepancies by location.",
}

INDEPENDENT = {
    "design": "Use the approved rules for style. Derive the exhibit from the decision and the available evidence. "
              "Consider two ways to show the comparison. Choose the one that makes the decisive relationship "
              "easiest to verify. Specify the title, units, labels, assumptions and sources. "
              "Build one primary exhibit around that comparison and an exact lookup. First identify the "
              "supported cases, benchmarks and exceptions the reader needs. For each additional panel, "
              "state what it reveals and align shared entities, periods or scenarios. Use common scales "
              "for like quantities. Move independent questions to separate pages when possible. "
              "Do not import a prior deal's facts or require an example page.",
    "review": "Rebuild the conclusion from the current evidence. Test the strongest competing explanation and "
              "check that the reader can trace each assumption to its effect. Inspect the rendered exhibit for "
              "misleading scales, overlap, repeated layouts and deviations from approved rules. "
              "Check for missing cases and benchmarks against the evidence. Hide each panel in turn. "
              "If the comparison and exact lookup remain equally clear, merge or remove redundant material. "
              "Preserve necessary definitions, exceptions and source notes.",
}

# A question, a guard against a misleading conclusion, and an optional layout.
TOPICS = {
    "pricing": (
        "What price can the buyer pay while meeting its required return?",
        "Separate temporary cash costs from recurring earnings effects. Hold unrelated assumptions fixed. "
        "Reconcile debt and exit proceeds, solve the break-even price and identify the evidence that would change the bid.",
        "Compare the price limit and the bid on a common scale across cases."),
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
        "Trace offers, ranges, entries and withdrawals by bidder and date. An unchanged count can hide a new bidder. "
        "Preserve screening criteria and distinguish invitations from bids, proposed participation from confirmed membership, "
        "and deadlines or intended dates from completed events. Keep redacted identities separate unless the source links them.",
        "Use a funnel for attrition within a stable cohort. For changing participants, consider dated rows with bidder columns "
        "and conditions beside each offer. Use a timeline for timing or re-entry."),
}
OPTIONS = {"stage": list(STAGES), "topic": list(TOPICS), "mode": ["house", "enhance", "independent"]}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["stage", "topic"],
          "properties": {k: {"type": "string", "enum": v} for k, v in OPTIONS.items()}}


def instructions(args, rules, failed):
    if not args:
        return "Choose a stage and topic from the tool schema."
    if any(k not in OPTIONS or v not in OPTIONS[k] for k, v in args.items()):
        raise ValueError("Invalid work brief option")
    stage = args["stage"]
    question, check, visual = TOPICS[args["topic"]]
    stages = INDEPENDENT if args.get("mode") == "independent" else {}
    parts = [question, stages.get(stage, STAGES[stage]), check]
    if stage in ("design", "review"):
        approved = rules({})
        if approved == failed:
            return failed
        parts.append("Keep an extra comparison, calculation basis or breakpoint only if removing it would hide "
                     "information needed to make or verify the decision. Link it directly to the affected figure.")
        parts.append(approved)
        if args.get("mode") == "enhance":
            parts.append("Optional visual if consistent with house rules. " + visual)
    return "\n".join(parts)
