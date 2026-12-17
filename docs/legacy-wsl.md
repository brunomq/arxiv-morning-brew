# Legacy note — Windows + WSL + Podman (original dev setup)

The original development machine ran rootless Podman inside a WSL instance. On
Linux/macOS with Podman, or Docker anywhere, none of these workarounds are
needed; they are kept here for reference.

- `scripts/run-podman.ps1` (PowerShell) starts the container for the WSL setup. It
  remaps `host.containers.internal` to the WSL gateway (on that setup the default
  resolves to a link-local address that refuses connections) and publishes the app
  on the VM IP instead of `localhost`.
- `scripts/fix-localhost.bat` (run once, as Administrator) adds a Windows
  portproxy so `http://localhost:8000` forwards to the WSL VM IP.
- `scripts/run-podman.sh` — Linux/macOS launcher: loads `.env`, builds the image
  and runs the container on `http://localhost:8000`.
