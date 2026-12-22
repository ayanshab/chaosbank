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

echo "3/3 Logging in as testuser and checking the home page..."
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

# Logging in is not enough: the home page also has to show money. It draws
# "$---" or "Could Not Load" when balancereader or transactionhistory is broken.
token=$(grep -i "^set-cookie: token=" <<< "$headers" | sed 's/^[^=]*=//; s/;.*//')
home_ok=false
for _ in $(seq 1 10); do
  page=$(curl -s -b "token=${token}" "${URL}/home")
  if grep -q 'id="current-balance"' <<< "$page" &&
     ! grep -qF -e '$---' -e 'Could Not Load' <<< "$page"; then
    home_ok=true
    break
  fi
  sleep 3
done
if [ "$home_ok" != "true" ]; then
  echo "FAIL: logged in, but the home page could not show the balance or history"
  exit 1
fi

echo "PASS: pods Ready, testuser can log in, balance and history load"
