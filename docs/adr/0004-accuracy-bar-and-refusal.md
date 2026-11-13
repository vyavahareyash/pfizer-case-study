# 0004. Explicit Refusal Policy on Missing Records (3-Rule Accuracy Bar)

## Context
When verifying stockist return claims, records may be missing, incomplete, or ambiguous in primary sales or master tables. Generative models default to guessing or interpolating missing facts to be helpful.

## Decision
The system enforces an inviolable refusal rule: if required data is absent or contradictory, the system must immediately output `"not found"` or `"needs a person"` and halt automated credit note recommendation. Guesses are treated as test failures.

## Consequences
- Guarantees zero ungrounded credit note approvals.
- Requires explicit operational handoff (`needs a person`) for manual investigation.
- Eliminates silent false positives in automated compliance auditing.
