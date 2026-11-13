# 0001. Prioritize CFA Claims & Expiry Return Validation over Demand Forecasting

## Context
The CFO requested an AI-driven demand forecasting tool to address rising expiry returns and falling fill rates across 36 SKUs. However, secondary sales data (stockist to chemist) is completely invisible to Pfizer, rendering statistical forecasting ungrounded, while field evidence and claims data show widespread leakage in fraudulent, stale, and over-invoiced expiry return claims.

## Decision
We focus the pilot exclusively on deterministic CFA claims and expiry return validation rather than building a demand forecasting engine.

## Consequences
- Immediate direct financial recovery by blocking invalid credit notes.
- Eliminates reliance on non-existent secondary sales data.
- Leaves macroeconomic and portfolio-level demand planning for future phases when distributor management system (DMS) integration is available.
