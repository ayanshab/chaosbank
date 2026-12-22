#!/usr/bin/env python3
"""Ledger invariant checker for ChaosBank.

Reads the Bank of Anthos ledger straight from its database and checks the
rules that must hold no matter what breaks. Every ACID experiment uses it:
check, break something, check again.

Usage:
    python3 scripts/ledger_check.py                       # check the ledger now
    python3 scripts/ledger_check.py --save before.json    # check and save a snapshot
    python3 scripts/ledger_check.py --compare before.json # check, and compare to a snapshot

Exit code 0 means PASS, 1 means at least one check FAILED.

Only the Python standard library is used, so there is nothing to install.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone

NAMESPACE = "chaosbank"


def run_sql(pod, sql):
    """Run a SQL query inside a database pod and return the rows.

    The database username, password and name are read from the pod's own
    environment ($POSTGRES_USER and friends), so no credentials live in this
    repo. The SQL is passed as $0 so the shell never has to re-quote it.
    """
    shell = 'PGPASSWORD="$POSTGRES_PASSWORD" psql -X -At -F "|" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$0"'
    out = subprocess.run(
        ["kubectl", "-n", NAMESPACE, "exec", pod, "--", "sh", "-c", shell, sql],
        check=True, capture_output=True, text=True,
    ).stdout
    return [line.split("|") for line in out.splitlines() if line]


def pod_env(pod, name):
    """Read one environment variable from a pod."""
    return subprocess.run(
        ["kubectl", "-n", NAMESPACE, "exec", pod, "--", "printenv", name],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


def load_ledger():
    rows = run_sql(
        "ledger-db-0",
        "SELECT transaction_id, from_acct, to_acct, from_route, to_route, amount, timestamp "
        "FROM transactions ORDER BY transaction_id",
    )
    return [
        {
            "id": int(r[0]), "from_acct": r[1].strip(), "to_acct": r[2].strip(),
            "from_route": r[3].strip(), "to_route": r[4].strip(),
            "amount": int(r[5]), "timestamp": r[6],
        }
        for r in rows
    ]


def load_known_accounts():
    return {r[0].strip() for r in run_sql("accounts-db-0", "SELECT accountid FROM users")}


def fingerprint(transactions):
    """One hash over every row. If any committed row changes or vanishes, the hash changes."""
    h = hashlib.sha256()
    for t in transactions:
        line = "|".join(str(t[k]) for k in
                        ("id", "from_acct", "to_acct", "from_route", "to_route", "amount", "timestamp"))
        h.update(line.encode() + b"\n")
    return h.hexdigest()


def analyze(transactions, known_accounts, local_route):
    """Compute balances and run every check. Returns (snapshot, results)."""
    balances = defaultdict(int)  # cents, only for accounts at this bank
    for t in transactions:
        if t["to_route"] == local_route:
            balances[t["to_acct"]] += t["amount"]
        if t["from_route"] == local_route:
            balances[t["from_acct"]] -= t["amount"]

    results = []

    def check(name, passed, detail, level="FAIL"):
        results.append({"check": name, "status": "PASS" if passed else level, "detail": detail})

    negative = {a: b for a, b in balances.items() if b < 0}
    check("no_negative_balances", not negative,
          f"{len(negative)} account(s) overdrawn: {negative}" if negative else "every account is at or above zero")

    bad_amounts = [t["id"] for t in transactions if t["amount"] <= 0]
    check("amounts_positive", not bad_amounts,
          f"transaction ids with amount <= 0: {bad_amounts}" if bad_amounts else "every amount is above zero")

    self_sends = [t["id"] for t in transactions
                  if t["from_acct"] == t["to_acct"] and t["from_route"] == t["to_route"]]
    check("no_self_transfers", not self_sends,
          f"transaction ids sent to the same account: {self_sends}" if self_sends else "no account paid itself")

    # Money sent to a local account number that no user owns. Upstream's demo
    # data creates a few of these on purpose, so this is a warning, not a failure.
    unknown = sorted(a for a in balances if a not in known_accounts)
    check("recipients_exist", not unknown,
          f"{len(unknown)} local account(s) with money but no owner: {unknown}" if unknown
          else "every local account has an owner", level="WARN")

    snapshot = {
        "taken_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "transaction_count": len(transactions),
        "max_transaction_id": transactions[-1]["id"] if transactions else 0,
        "fingerprint": fingerprint(transactions),
        "local_routing_number": local_route,
        "total_local_balance_cents": sum(balances.values()),
        "balances_cents": dict(sorted(balances.items())),
    }
    return snapshot, results


def compare(before, transactions):
    """Durability check: every transaction that existed before must still exist, unchanged."""
    old = [t for t in transactions if t["id"] <= before["max_transaction_id"]]
    same = len(old) == before["transaction_count"] and fingerprint(old) == before["fingerprint"]
    new_count = len(transactions) - len(old)
    if same:
        detail = f"all {before['transaction_count']} earlier transactions are intact; {new_count} new since"
    else:
        detail = (f"earlier transactions changed or disappeared: had {before['transaction_count']}, "
                  f"now {len(old)} with id <= {before['max_transaction_id']}")
    return {"check": "committed_transactions_intact", "status": "PASS" if same else "FAIL", "detail": detail}


def main():
    parser = argparse.ArgumentParser(description="Check the ChaosBank ledger's invariants.")
    parser.add_argument("--save", metavar="FILE", help="save a snapshot to FILE")
    parser.add_argument("--compare", metavar="FILE", help="compare against a snapshot saved earlier")
    args = parser.parse_args()

    local_route = pod_env("ledger-db-0", "LOCAL_ROUTING_NUM")
    transactions = load_ledger()
    snapshot, results = analyze(transactions, load_known_accounts(), local_route)

    if args.compare:
        with open(args.compare) as f:
            results.append(compare(json.load(f), transactions))

    print(f"Ledger: {snapshot['transaction_count']} transactions, "
          f"{len(snapshot['balances_cents'])} local accounts, "
          f"${snapshot['total_local_balance_cents'] / 100:,.2f} held in total")
    for r in results:
        print(f"  [{r['status']}] {r['check']}: {r['detail']}")

    if args.save:
        snapshot["results"] = results
        with open(args.save, "w") as f:
            json.dump(snapshot, f, indent=2)
        print(f"Snapshot saved to {args.save}")

    failed = any(r["status"] == "FAIL" for r in results)
    print("RESULT: FAIL" if failed else "RESULT: PASS")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
