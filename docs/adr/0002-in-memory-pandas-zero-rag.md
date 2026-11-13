# 0002. In-Memory Pandas Lookups Instead of Database or Vector Store (Zero-RAG)

## Context
The pilot dataset consists of ~94k primary sales rows, ~4.5k expiry claims, and small SKU, batch, and stockist master tables. The application is deployed serverless on Vercel Hobby plan with a 300s timeout, 500MB bundle limit, and strict zero-budget infrastructure constraints.

## Decision
We load and index all CSV data directly into memory using Pandas at application startup instead of deploying an external database, vector store, or RAG embedding pipeline.

## Consequences
- Sub-millisecond, deterministic fact lookups without external network hops or connection latency.
- Zero infrastructure maintenance and zero database hosting costs.
- Memory footprint must remain within Vercel's limits; datasets cannot grow beyond what fits in serverless container RAM.
