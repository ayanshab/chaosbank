#!/usr/bin/env python3
"""Create fake users and give each one money to move around.

Safe to run again: existing users are logged in instead of re-created, and a
user only gets a deposit if their balance is zero.

Usage:  python3 scripts/seed.py [--users 10] [--dollars 1000]
"""

import argparse

import bank_client as bank


def main():
    parser = argparse.ArgumentParser(description="Seed ChaosBank with fake users.")
    parser.add_argument("--users", type=int, default=10)
    parser.add_argument("--dollars", type=int, default=1000, help="starting deposit per user")
    args = parser.parse_args()

    with bank.tunnel():
        for name in bank.usernames(args.users):
            token = bank.login(name)
            action = "exists"
            if token is None:
                token = bank.signup(name)
                action = "created"
            loaded, page = bank.home_page(token)
            if not loaded:
                raise SystemExit(f"could not read the balance for {name}. Try: make smoke")
            money = ""
            if "$0.00" in page.split('id="current-balance"')[1].split("</span>")[0]:
                if not bank.deposit(token, args.dollars):
                    raise SystemExit(f"deposit failed for {name}")
                money = f", deposited ${args.dollars:,}"
            print(f"{name}: account {bank.account_id(token)} {action}{money}")
    print(f"Done: {args.users} users ready.")


if __name__ == "__main__":
    main()
