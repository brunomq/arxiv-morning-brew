@echo off
rem ============================================================
rem  Restore http://localhost:8000 access for the Podman app.
rem  Run this as Administrator (right-click -> Run as administrator).
rem  The WSL VM IP can change after a reboot; re-run this if the
rem  app stops responding on localhost after restarting WSL.
rem ============================================================
for /f %%i in ('wsl -d podman-machine-default -- sh -c "ip -4 addr show eth0 ^| grep -oP 'inet \K[\d.]+'"') do set VM_IP=%%i
echo WSL VM IP: %VM_IP%
netsh interface portproxy delete v4tov4 listenaddress=127.0.0.1 listenport=8000 >nul 2>&1
netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=8000 connectaddress=%VM_IP% connectport=8000
netsh interface portproxy show v4tov4
echo.
echo Done. Try http://localhost:8000
pause
