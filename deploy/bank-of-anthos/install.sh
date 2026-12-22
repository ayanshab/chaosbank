#!/usr/bin/env bash
# Deploy Bank of Anthos, pinned to upstream tag v0.6.11, into the chaosbank namespace.
#
# Why a script instead of kustomize: upstream has no kustomization.yaml, and
# kustomize rejects two manifests that both define the ConfigMap
# "demo-data-config". `kubectl apply` accepts that duplicate because applying
# the same object twice is harmless.
#
# This script is idempotent: running it twice gives the same result as running
# it once. The second run should print "unchanged" for everything.
set -euo pipefail

VERSION="v0.6.11"
NAMESPACE="chaosbank"
BASE="https://raw.githubusercontent.com/GoogleCloudPlatform/bank-of-anthos/${VERSION}"

# loadgenerator.yaml is left out on purpose: it sends constant fake traffic,
# which would blur the baselines we record later.
FILES=(
  extras/jwt/jwt-secret.yaml
  kubernetes-manifests/config.yaml
  kubernetes-manifests/accounts-db.yaml
  kubernetes-manifests/ledger-db.yaml
  kubernetes-manifests/balance-reader.yaml
  kubernetes-manifests/ledger-writer.yaml
  kubernetes-manifests/transaction-history.yaml
  kubernetes-manifests/userservice.yaml
  kubernetes-manifests/contacts.yaml
  kubernetes-manifests/frontend.yaml
)

kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -

# Upstream turns on Google Cloud tracing for each service. On a laptop there
# are no Google credentials, so the services crash at startup.
#
# We switch tracing off in the manifest itself, before it reaches the cluster.
# (The old way applied "true" and then flipped it to "false" afterwards, which
# made Kubernetes roll every service twice on each deploy.)
#
# The sed command finds the line "name: ENABLE_TRACING", moves to the next
# line (its value), and changes "true" to "false".
for file in "${FILES[@]}"; do
  echo "Applying ${file}"
  curl -fsSL "${BASE}/${file}" \
    | sed '/name: ENABLE_TRACING/{n;s/"true"/"false"/}' \
    | kubectl apply -n "$NAMESPACE" -f -
done
