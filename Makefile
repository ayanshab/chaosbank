# ChaosBank: one-command setup, teardown and checks.
# Make sure you're in the repo root when you run these.

CLUSTER_NAME := chaosbank
NAMESPACE := chaosbank

.PHONY: up down cluster-up deploy status smoke check seed baseline

# Rebuild everything from zero: cluster, then the bank.
up: cluster-up deploy

# Create the kind cluster only if it doesn't already exist, so re-running is safe.
cluster-up:
	kind get clusters | grep -qx $(CLUSTER_NAME) || kind create cluster --config cluster/kind-config.yaml

# Deploy (or re-deploy) Bank of Anthos into the cluster.
deploy:
	./deploy/bank-of-anthos/install.sh

# Delete the whole cluster. Fast and clean: nothing is left behind.
down:
	kind delete cluster --name $(CLUSTER_NAME)

# Show the nodes and the bank's pods.
status:
	kubectl get nodes
	kubectl -n $(NAMESPACE) get pods

# Yes/no check: is the bank healthy and can testuser log in?
smoke:
	./scripts/smoke-test.sh

# Check the ledger's invariants (no overdrafts, valid amounts, and more).
# For before/after snapshots, call the script directly with --save and --compare.
check:
	python3 scripts/ledger_check.py

# Create fake users with money. Safe to run again.
seed:
	python3 scripts/seed.py

# Send 100 payments and record success rate and latency.
baseline:
	python3 scripts/steady_state.py
