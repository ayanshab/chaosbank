# ChaosBank

A sandbox bank that I break on purpose to answer two questions:

1. **Does the money stay correct when things fail?** The ledger should keep its ACID guarantees even when services crash, the network slows down, or the database restarts.
2. **Do the defenses notice when security controls break?** When a control is switched off or misconfigured, how fast is it detected, and does the system fail safely?

ChaosBank runs Google's open-source [Bank of Anthos](https://github.com/GoogleCloudPlatform/bank-of-anthos) on a local Kubernetes cluster ([kind](https://kind.sigs.k8s.io/)) with synthetic data only. Nothing here touches real money, real customers, or the internet. See [docs/scope.md](docs/scope.md) for the rules of engagement.

> **Status:** in progress. Setting up the sandbox (milestone 1).

## Roadmap

- [ ] **Sandbox:** Bank of Anthos running on a local kind cluster, one command to rebuild
- [ ] **Track 1, ACID under chaos:** atomicity, consistency, isolation and durability experiments against the ledger
- [ ] **Track 2, security chaos:** break one security control at a time and measure time to detect
- [ ] **Track 3, detection and response:** logs, metrics, traces and runtime alerts in one dashboard, plus runbooks
- [ ] **Track 4, AI-era defenses:** transaction anomaly model vs rule-based alerts, load testing, alert triage

## Planned stack

| Layer | Tool |
|---|---|
| Banking app | Bank of Anthos |
| Cluster | kind |
| Chaos | Chaos Mesh |
| Runtime detection | Falco |
| SIEM | Wazuh |
| Policy | OPA Gatekeeper (Rego) |
| Secrets | Vault |
| Observability | Prometheus, Grafana, OpenTelemetry |
| ML | scikit-learn |

## License

Apache-2.0. Bank of Anthos is also Apache-2.0 and is used unmodified from upstream.
