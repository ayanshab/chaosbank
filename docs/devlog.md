# Devlog

Short notes on what I tried, what broke, and what I learned. Newest first.

## Milestone 1: sandbox up (Dec 12, 2026)

**Goal:** one command rebuilds a local Bank of Anthos on kind, and a smoke test proves it works.

**What I built**
- 3-node kind cluster (1 control plane, 2 workers), so pod and node failures force real rescheduling
- Install script that deploys Bank of Anthos v0.6.11, pinned, into its own namespace
- Makefile with `up`, `down`, `status` and `smoke`
- Smoke test that checks pods are Ready, the login page loads, and the demo user can log in and receive an authentication token.

**What broke**
- My first attempt was using Kustomize with the upstream manifests. That didn't work because upstream doesn't have a kustomization.yaml, and two of the manifests define the same demo-data-config ConfigMap. Instead of trying to force Kustomize to work, I switched to a shell install script that pulls in the specific upstream manifests I need using kubectl apply.
- After the first deploy, pretty much every service started crash-looping. I checked the logs and found DefaultCredentialsError. Bank of Anthos enables Google Cloud Trace by default, and since I'm running everything locally, I don't have GCP credentials configured. I turned off tracing with ENABLE_TRACING=false across the deployments and added that step to the install script so I don't run into the same issue every time.
- make up failed once with an etcdserver: request timed out error while creating the cluster. My laptop was busy during cluster creation, so I reran make up and it worked. No configuration changes were needed.

**What I learned**
- Pinning a version gives me a consistent starting point. If something breaks during an experiment, I want to know whether it was caused by my changes rather than an upstream update.
- Getting the application running isn't enough. I need a repeatable way to verify that it's healthy before I start introducing failures. That's why the smoke test is part of the setup rather than something I run manually whenever I feel like it.

**Next:** Build a ledger invariant checker. Before experimenting with ACID properties, I need a reliable way to verify that money isn't being created, lost, or duplicated when things go wrong.
