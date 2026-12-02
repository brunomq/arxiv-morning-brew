$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ImageName = "arxiv-morning-brew"
$ContainerName = "arxiv-morning-brew"

# Ensure data directory exists
$dataDir = Join-Path $ProjectRoot "data"
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null

# Stop and remove existing container if present
podman rm -f $ContainerName 2>$null | Out-Null

# Build image
podman build -t $ImageName $ProjectRoot

# Read env vars with defaults
$adminUsername = if ($env:ADMIN_USERNAME) { $env:ADMIN_USERNAME } else { "admin" }
$adminPassword = if ($env:ADMIN_PASSWORD) { $env:ADMIN_PASSWORD } else { "changeme" }
$llmProvider = if ($env:LLM_PROVIDER) { $env:LLM_PROVIDER } else { "lmstudio" }
$llmBaseUrl = if ($env:LLM_BASE_URL) { $env:LLM_BASE_URL } else { "http://host.containers.internal:1234/v1" }
$llmModel = if ($env:LLM_MODEL) { $env:LLM_MODEL } else { "gemma-4-26b-a4b-it-heretic@q4_k_m" }
$llmApiKey = if ($env:LLM_API_KEY) { $env:LLM_API_KEY } else { "" }

# Resolve the Windows host IP (WSL gateway). host.containers.internal
# defaults to 169.254.1.2 in this custom podman-machine-default setup
# and refuses connections, so we remap it to the real host.
$hostGw = (& wsl -d podman-machine-default -- ip route show default 2>$null) -split ' ' | Select-Object -Index 2
if (-not $hostGw) { $hostGw = "172.17.48.1" }

# Resolve the WSL VM IP (pasta refuses loopback connections, so the app
# is reachable at http://<vm-ip>:8000; run scripts\fix-localhost.bat as
# admin once to also get http://localhost:8000 via a portproxy).
$vmIp = (& wsl -d podman-machine-default -- sh -c "ip -4 addr show eth0 | grep -oP 'inet \K[\d.]+'" 2>$null) | Select-Object -Last 1
if (-not $vmIp) { $vmIp = $hostGw }

# Run container
podman run -d `
  --name $ContainerName `
  -p 8000:8000 `
  --add-host "host.containers.internal=$hostGw" `
  -v "$($dataDir):/data:Z" `
  -e DATABASE_URL=sqlite+aiosqlite:////data/arxiv_morning_brew.db `
  -e ADMIN_USERNAME="$adminUsername" `
  -e ADMIN_PASSWORD="$adminPassword" `
  -e LLM_PROVIDER="$llmProvider" `
  -e LLM_BASE_URL="$llmBaseUrl" `
  -e LLM_MODEL="$llmModel" `
  -e LLM_API_KEY="$llmApiKey" `
  $ImageName

Write-Host "Container started."
Write-Host "  App:       http://$vmIp`:8000"
Write-Host "  (localhost:8000 also works after running scripts\fix-localhost.bat as admin)"
