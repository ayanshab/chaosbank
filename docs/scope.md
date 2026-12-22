# Scope and rules of engagement

ChaosBank is a lab. These rules apply to every experiment in this repo.

## In scope

- Bank of Anthos running on a local kind cluster on my own machine
- Synthetic users, accounts and transactions only
- Failure injection inside that cluster: killing pods, adding network delay, partitioning the network, crashing databases
- Misconfiguring or disabling security controls inside that cluster on purpose
- Open-source detection, policy and observability tools

## Out of scope

- Real banks, real customer data, or real money
- Anything exposed to the internet: the cluster is only reachable from localhost
- Any system I don't own
- Building attack tools or malware

## Safety rules

- Every experiment has a written hypothesis and a way to roll back before it runs.
- Start with the smallest possible fault, then increase it.
- Secrets in this repo are demo values for a local lab. Never reuse them anywhere else.
