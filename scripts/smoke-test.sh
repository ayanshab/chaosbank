#!/usr/bin/env bash
# Smoke test: is the bank healthy, and can a user log in?
#
# Run this before you break anything. It gives you a plain yes/no answer, which
# every chaos experiment later uses as its "is the bank healthy?" check.
set -euo pipefail

NAMESPACE="chaosbank"
LOCAL_PORT="18080"
URL="http://localhost:${LOCAL_PORT}"

echo "1/3 Waiting for every pod to be Ready (up to 5 minutes)..."
kubectl -n "$NAMESPACE" wait --for=condition=Ready pod --all --timeout=300s

echo "2/3 Opening a tunnel to the frontend..."
kubectl -n "$NAMESPACE" port-forward svc/frontend "${LOCAL_PORT}:80" >/dev/null 2>&1 &
PF_PID=$!
trap 'kill "$PF_PID" 2>/dev/null || true' EXIT

# The tunnel takes a moment to open, so retry for up to 20 seconds.
for _ in $(seq 1 20); do
  if curl -s -o /dev/null "${URL}/login"; then
    break
  fi
  sleep 1
done

echo "3/3 Checking the login page and logging in as testuser..."
status=$(curl -s -o /dev/null -w "%{http_code}" "${URL}/login")
if [ "$status" != "200" ]; then
  echo "FAIL: login page returned HTTP ${status}"
  exit 1
fi

# A successful login sets a "token" cookie. The demo user is a fake account.
headers=$(curl -s -i -X POST -d "username=testuser&password=bankofanthos" "${URL}/login")
if ! grep -qi "^set-cookie: token=" <<< "$headers"; then
  echo "FAIL: login did not return a token cookie"
  exit 1
fi

echo "PASS: all pods are Ready, the login page loads, and testuser can log in"
