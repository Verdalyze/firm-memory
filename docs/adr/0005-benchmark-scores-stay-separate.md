# Real filed board books are the answer key, and the four scores stay separate

A public benchmark task gives a model the facts of a real deal (from the proxy) and compares its board book with the one the banker actually filed. No public benchmark measures adherence to one firm's standard, so we combine borrowed methods and report them as four separate scores, never blended:

1. Banker-grade: blind pairwise comparison against the real deck (after OpenAI GDPval).
2. Not AI-looking: whether a judge can tell the output is AI-made; the target is chance.
3. Content: pass/fail rubric checks (after Mercor APEX).
4. Design flaws: counted (after PPTEval and SlideAudit).

Keeping them separate shows which goal is failing. Humans judge a sample to keep the model judge calibrated.
