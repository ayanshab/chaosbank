# Ledger invariants

`scripts/ledger_check.py` (or `make check`) reads the ledger straight from its database and checks the rules below. Every ACID experiment runs it before and after the fault.

## How the ledger works

Bank of Anthos stores money as one append-only table, `TRANSACTIONS`. Each transfer is one row: from account, to account, both routing numbers, amount in cents, timestamp. **Balances are not stored anywhere.** A balance is the sum of money in minus money out across all rows.

Accounts at this bank have routing number `883745000`. Anything else is an outside bank. Demo data starts each user with deposits from an outside account, then random transfers between users.

## The checks

| Check | Rule | Catches | Level |
|---|---|---|---|
| `no_negative_balances` | No local account is below zero | Overdrafts, double spends (Isolation) | FAIL |
| `amounts_positive` | Every amount is above zero | Invalid transfers that slipped through validation (Consistency) | FAIL |
| `no_self_transfers` | No account sends money to itself | Invalid transfers (Consistency) | FAIL |
| `recipients_exist` | Every local account that holds money has an owner | Money sent to account numbers no user owns | WARN |
| `committed_transactions_intact` | With `--compare`, every transaction in the earlier snapshot is still there, unchanged | Lost or altered committed transfers (Durability) | FAIL |

`recipients_exist` is a warning because upstream's demo data does this on purpose: when the random sender and recipient are the same user, it sends the money to a random account number instead. So a fresh bank already has a few. A new one appearing during an experiment is still worth investigating.

## Why there's no "total money stays the same" check

The scope doc's core rule is that money is never created or lost. With a stored-balance design you would test that by summing balances. Here it can't fail: because every balance is computed from the same rows, an internal transfer adds to one account exactly what it takes from another. The sum of local balances always equals outside deposits minus outside withdrawals, by arithmetic.

So the real risks move elsewhere:
- **Rows that should never have been written,** such as a second transfer that overdraws an account. `no_negative_balances` catches these.
- **Rows that disappear,** such as a crash losing committed data. `committed_transactions_intact` catches these by hashing every row in a snapshot and re-hashing the same rows later.

## Credentials

The script reads the database username, password and name from the database pod's own environment, so no credentials are stored in this repo.
