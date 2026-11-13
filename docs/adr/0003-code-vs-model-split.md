# 0003. Strict Code vs Model Split (Deterministic Rules in Python)

## Context
Under the 3-Rule Accuracy Bar, every batch, date, quantity, price, and decision must be strictly sourced from official data and policy clauses. LLMs are non-deterministic and prone to calculation hallucinations and policy drift.

## Decision
All commercial calculations, policy limits (claim eligibility windows, RSL cutoffs, quantity caps), and state routing are implemented as pure deterministic Python functions with unit tests. The LLM is restricted solely to unstructured email text parsing and drafting human-readable explanations citing code outputs.

## Consequences
- 100% reproducible audit trail for claim approval, rejection, or escalation.
- Zero financial loss due to model hallucinations.
- LLM prompt updates cannot inadvertently break financial or regulatory policy rules.
