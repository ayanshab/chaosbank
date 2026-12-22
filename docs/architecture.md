# Architecture

ChaosBank runs Google's [Bank of Anthos](https://github.com/GoogleCloudPlatform/bank-of-anthos) v0.6.11 unmodified, on a 3-node kind cluster (1 control plane, 2 workers), in the `chaosbank` namespace.

```mermaid
flowchart LR
    user([Browser]) --> frontend

    subgraph accounts [Accounts]
        userservice --> accountsdb[(accounts-db<br/>Postgres)]
        contacts --> accountsdb
    end

    subgraph ledger [Ledger: where the money is]
        ledgerwriter --> ledgerdb[(ledger-db<br/>Postgres)]
        balancereader --> ledgerdb
        transactionhistory --> ledgerdb
    end

    frontend --> userservice
    frontend --> contacts
    frontend --> balancereader
    frontend --> ledgerwriter
    frontend --> transactionhistory
    ledgerwriter -- "checks balance<br/>before saving" --> balancereader
```

## Services

| Service | Language | What it does | Touches money? |
|---|---|---|---|
| frontend | Python | Web UI: login, balance, send and deposit | Passes requests on |
| userservice | Python | Creates users, checks passwords, issues login tokens (JWT) | No |
| contacts | Python | Saved payees for each user | No |
| ledgerwriter | Java | Validates and saves new transfers | **Yes, writes** |
| balancereader | Java | Computes balances from the ledger, with a cache | **Yes, reads** |
| transactionhistory | Java | Lists past transfers | Reads |
| accounts-db | Postgres | Users and contacts | No |
| ledger-db | Postgres | The ledger: one append-only `TRANSACTIONS` table | **Yes** |

## Things that matter for the chaos experiments

- **A transfer is one row.** The ledger stores each transfer as a single row (from, to, amount). Balances are not stored; they are summed from the rows. So a half-written transfer is unlikely, which makes Atomicity strong by design.
- **The balance check and the save are two steps in two services.** ledgerwriter asks balancereader for the sender's balance, then saves the row. Two transfers from the same account at the same moment could both pass the check. That is the main target of the Isolation experiment.
- **Logins use a JWT signed with a demo key** that is committed in the upstream repo. Fine for a local lab, and a target for the security track later.
- **Tracing is turned off** in `deploy/bank-of-anthos/install.sh`, because upstream sends traces to Google Cloud and crashes without credentials.
