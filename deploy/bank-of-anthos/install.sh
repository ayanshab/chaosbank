#!/usr/bin/env bash
# Deploy Bank of Anthos, pinned to upstream tag v0.6.11, into the chaosbank namespace.
#
# Why a script instead of kustomize: upstream has no kustomization.yaml, and
# kustomize rejects two manifests that both define the ConfigMap
# "demo-data-config". `kubectl apply` accepts that duplicate because applying
# the same object twice is harmless.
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

for file in "${FILES[@]}"; do
  echo "Applying ${file}"
  kubectl apply -n "$NAMESPACE" -f "${BASE}/${file}"
done
