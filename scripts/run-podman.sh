#!/usr/bin/env bash
# run-podman.sh — build & run arxiv-morning-brew with rootless Podman.
#
# Targets Linux and macOS (bash 3.2+). Windows users: use scripts/run-podman.ps1.
#
# Usage:
#   cp .env.example .env    # once — set LLM_API_KEY + admin credentials
#   ./scripts/run-podman.sh
#
# Configuration is read from ./.env (the same file docker compose uses).
# Variables exported in your shell override it.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE_NAME="arxiv-morning-brew"
CONTAINER_NAME="arxiv-morning-brew"
ENV_FILE="$PROJECT_ROOT/.env"
OS="$(uname -s)"

cd "$PROJECT_ROOT"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: .env not found in $PROJECT_ROOT" >&2
  echo "       cp .env.example .env   # then set LLM_API_KEY and admin credentials" >&2
  exit 1
fi

# Load .env (exported, so the ${VAR:-default} expansions below see its values).
set -a
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a

# SELinux relabeling (:Z) only applies on Linux; the macOS Podman VM shares
# the path as-is and does not need it.
VOLUME_SUFFIX=""
if [[ "$OS" == "Linux" ]]; then
  VOLUME_SUFFIX=":Z"
fi

# On Linux, map host.containers.internal to the host gateway so a local LLM
# server on the host is reachable from the container. (On macOS, Podman
# provides host.containers.internal out of the box; the flag is not needed.)
ADD_HOST_FLAG=""
if [[ "$OS" == "Linux" ]]; then
  ADD_HOST_FLAG="--add-host=host.containers.internal:host-gateway"
fi

mkdir -p "$PROJECT_ROOT/data"

podman rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
podman build -t "$IMAGE_NAME" "$PROJECT_ROOT"

# shellcheck disable=SC2086  # ADD_HOST_FLAG is intentionally word-split
podman run -d \
  --name "$CONTAINER_NAME" \
  -p 8000:8000 \
  $ADD_HOST_FLAG \
  -v "$PROJECT_ROOT/data:/data$VOLUME_SUFFIX" \
  -e DATABASE_URL="sqlite+aiosqlite:////data/arxiv_morning_brew.db" \
  -e ADMIN_USERNAME="${ADMIN_USERNAME:-admin}" \
  -e ADMIN_PASSWORD="${ADMIN_PASSWORD:-changeme}" \
  -e ADMIN_SESSION_SECRET="${ADMIN_SESSION_SECRET:-change-me-in-production}" \
  -e LLM_PROVIDER="${LLM_PROVIDER:-openrouter}" \
  -e LLM_BASE_URL="${LLM_BASE_URL:-https://openrouter.ai/api/v1}" \
  -e LLM_MODEL="${LLM_MODEL:-deepseek/deepseek-v4-flash}" \
  -e LLM_API_KEY="${LLM_API_KEY:-}" \
  "$IMAGE_NAME"

if [[ "${LLM_PROVIDER:-openrouter}" == "openrouter" && -z "${LLM_API_KEY:-}" ]]; then
  echo "WARNING: LLM_PROVIDER=openrouter but LLM_API_KEY is empty — summaries will fail." >&2
fi

echo ""
echo "Container started."
echo "  App:   http://localhost:8000"
echo "  Logs:  podman logs -f $CONTAINER_NAME"
echo "  Stop:  podman stop $CONTAINER_NAME"
