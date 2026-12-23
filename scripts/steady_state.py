#!/usr/bin/env python3
"""Measure what "normal" looks like, before anything is broken.

Sends small payments between the seeded users, one at a time, and records how
many succeed and how long they take. Then it asks the ledger whether it agrees
with what the client was told.

Usage:  python3 scripts/steady_state.py [--payments 100]
"""

import argparse
import json
import os
import random
import statistics
import time
from collections import Counter
from datetime import datetime, timezone

import bank_client as bank
from ledger_check import load_ledger

OUTPUT = "results/steady-state.json"


def percentile(values, pct):
    """The value that pct percent of the measurements are at or below."""
    ordered = sorted(values)
    index = max(0, -(-len(ordered) * pct // 100) - 1)
    return ordered[index]


def main():
    parser = argparse.ArgumentParser(description="Measure ChaosBank's steady state.")
    parser.add_argument("--payments", type=int, default=100)
    parser.add_argument("--users", type=int, default=10)
    args = parser.parse_args()

    rows_before = load_ledger()
    last_id = rows_before[-1]["id"] if rows_before else 0

    latencies, acknowledged, failed = [], Counter(), 0
    reads, reads_ok = 0, 0

    with bank.tunnel():
        users = []
        for name in bank.usernames(args.users):
            token = bank.login(name)
            if token is None:
                raise SystemExit(f"{name} cannot log in. Run: make seed")
            users.append((token, bank.account_id(token)))

        for i in range(1, args.payments + 1):
            (token, sender), (_, recipient) = random.sample(users, 2)
            cents = random.randint(1, 500)
            start = time.perf_counter()
            try:
                ok = bank.pay(token, recipient, cents)
            except OSError:
                ok = False
            latencies.append((time.perf_counter() - start) * 1000)
            if ok:
                acknowledged[(sender, recipient, cents)] += 1
            else:
                failed += 1
            if i % 10 == 0:
                reads += 1
                reads_ok += bank.home_page(token)[0]
                print(f"  {i}/{args.payments} payments sent, {failed} failed")

    new_rows = Counter(
        (t["from_acct"], t["to_acct"], t["amount"]) for t in load_ledger() if t["id"] > last_id
    )
    succeeded = sum(acknowledged.values())
    report = {
        "taken_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "payments_sent": args.payments,
        "success_rate_percent": round(100 * succeeded / args.payments, 1),
        "latency_ms": {
            "p50": round(statistics.median(latencies)),
            "p95": round(percentile(latencies, 95)),
            "max": round(max(latencies)),
        },
        "home_page_loads_percent": round(100 * reads_ok / reads, 1) if reads else None,
        # Told "successful" but not in the ledger, and the other way round.
        "acknowledged_but_missing": sum((acknowledged - new_rows).values()),
        "in_ledger_but_not_acknowledged": sum((new_rows - acknowledged).values()),
    }

    os.makedirs("results", exist_ok=True)
    with open(OUTPUT, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps(report, indent=2))
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
