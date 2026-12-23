# Steady state

Before introducing failures, I need to know what the system looks like when everything is working normally. This gives me a reference point to compare against when I start introducing latency, killing services, or testing the ledger under different failure conditions.

## How to reproduce

```bash
make up         # Start cluster and bank
make smoke      # must PASS
make seed       # 10 fake users with $1,000 each
make baseline   # 100 payments, one at a time
make check      # ledger invariants still hold
```

The workload is intentionally light. I'm not trying to push the system to its limits here. I want a clean reference point with no injected failures or competing requests.

Payments run one at a time so I can measure normal response times without concurrency affecting the results. Latency is measured from the client sending a payment request to receiving its response.

## Baseline

Results are recorded in results/steady-state.json. These numbers will serve as the baseline for future experiments.

| Measure | Value |
|---|---|
| Payment success rate | |
| Latency p50 / p95 / max (ms) | |
| Home page loads | |
| Acknowledged but missing from ledger | |
| In ledger but not acknowledged | |

## What I'm Looking For

At this stage, the main thing is consistency. All 100 payments should complete successfully, and every acknowledged payment should be reflected in the ledger.

If the ledger checks pass and the response times are reasonably consistent, I have a baseline to work against. When I start breaking things, I'll be able to compare the results against this run instead of guessing what normal looks like.
