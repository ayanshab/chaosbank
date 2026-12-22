# Setup

This is how I run ChaosBank on Windows 11 with WSL2. It should also work on Linux or macOS with Docker installed.

## Prerequisites

| Tool | Why |
|---|---|
| Docker Desktop (WSL2 backend, Ubuntu integration on) | kind runs Kubernetes nodes as Docker containers |
| WSL2 with Ubuntu | All commands and scripts in this repo are bash |
| kind | Creates the local Kubernetes cluster |
| kubectl | Talks to the cluster |
| make, git, curl | Run the targets, clone the repo, smoke test |

Give Docker at least 4 CPUs and 8 GB of RAM. On WSL2, set this in `C:\Users\<you>\.wslconfig`:

```ini
[wsl2]
memory=8GB
processors=4
```

Then run `wsl --shutdown` in PowerShell and restart Docker Desktop.

## Quick start

From the repo root, inside Ubuntu:

```bash
make up      # create the cluster and deploy the bank (several minutes the first time)
make status  # nodes and pods
make smoke   # PASS means the bank is healthy and testuser can log in
make down    # delete everything
```

## Open the bank in a browser

```bash
kubectl -n chaosbank port-forward svc/frontend 18080:80
```

Then open http://localhost:18080 in your Windows browser and log in with the demo account `testuser` / `bankofanthos`. Press Ctrl+C in Ubuntu to close the tunnel.

## Problems I hit, and the fixes

| Symptom | Cause | Fix |
|---|---|---|
| Ubuntu closes with `0x80370114` | Windows features for WSL2 are off | Turn on "Virtual Machine Platform" and "Windows Subsystem for Linux" in "Turn Windows features on or off", then restart |
| `docker` not found inside Ubuntu | Docker Desktop isn't connected to the distro | Docker Desktop > Settings > Resources > WSL integration > turn on Ubuntu |
| `permission denied ... docker.sock` | Linux user isn't in the `docker` group | `sudo usermod -aG docker $USER`, then `wsl --shutdown` and reopen |
| Services crash with `DefaultCredentialsError` | Upstream turns on Google Cloud tracing | `install.sh` sets `ENABLE_TRACING=false` on every deployment |
| `make up` fails with `etcdserver: request timed out` | Machine busy during cluster creation | Run `make up` again |
| Extra pods for a few minutes after deploy | Turning tracing off triggers a second rollout | Wait; the old pods shut down on their own |
