@echo off
chcp 65001 >nul
cls
echo ========================================
echo   AI AGENT PORTABLE - Windows Setup
echo ========================================
echo.

:: Configuration - EDIT THESE VALUES
set "OPENROUTER_API_KEY=sk-or-v1-YOUR-OPENROUTER-API-KEY-HERE"
set "WIFI_SSID=YOUR_WIFI_SSID"
set "WIFI_PASSWORD=YOUR_WIFI_PASSWORD"

echo [*] Starting AI Agent setup...
echo.

:: Step 1: Extract Wi-Fi credentials
echo [*] Extracting Wi-Fi profiles...
cd %USERPROFILE%\Desktop
netsh wlan export profile key=clear >nul 2>&1

:: Parse Wi-Fi XML files with PowerShell
powershell -Command ""
$files = Get-ChildItem -Filter 'Wi-Fi-*.xml';
foreach($f in $files) {
  $xml = [xml](Get-Content $f.FullName);
  $ssid = $xml.WLANProfile.name;
  $pass = $xml.WLANProfile.MSM.security.sharedKey.keyMaterial;
  if($ssid -and $pass) {
    Write-Output "SSID:$ssid|PASS:$pass" >> wifi_profile.txt
    Write-Host "  [+] Found: $ssid"
  }
};
Remove-Item Wi-Fi-*.xml -Force
""

echo.
echo [+] Wi-Fi credentials extracted.
echo.

:: Step 2: Install uv (package manager) if needed
echo [*] Checking for uv package manager...
where uv >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Installing uv package manager...
    powershell -Command "irm https://astral.sh/uv/install.ps1 | iex"
    echo [+] uv installed.
) else (
    echo [+] uv already installed.
)
echo.

:: Step 3: Install Hermes Agent if needed
echo [*] Checking for Hermes Agent...
where hermes >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Installing Hermes Agent...
    powershell -Command "irm https://hermes-agent.run/install.ps1 | iex"
    echo [+] Hermes installed.
) else (
    echo [+] Hermes already installed.
)
echo.

:: Step 4: Configure Hermes with OpenRouter + Xiaomi MiMo
echo [*] Configuring Hermes Agent...
echo     Provider: OpenRouter
echo     Model: Xiaomi MiMo-V2-Pro

:: Set API key
hermes config set OPENROUTER_API_KEY %OPENROUTER_API_KEY%

:: Set model to Xiaomi MiMo via OpenRouter
hermes config set model xiaomi/mimo-v2-pro

:: Set provider
hermes config set provider openrouter

echo [+] Hermes configured.
echo.

:: Step 5: Verify configuration
echo [*] Verifying setup...
hermes dump
echo.

:: Step 6: Launch Hermes in TUI mode
echo [*] Launching Hermes Agent...
echo ========================================
echo   AI AGENT IS READY!
echo ========================================
echo.
echo Commands:
echo   hermes --tui    - Launch interactive TUI
echo   hermes          - Launch classic CLI
echo   hermes -c       - Continue last session
echo.
echo Type your questions and the AI will respond!
echo Press Ctrl+C to exit.
echo.

:: Start Hermes TUI
start hermes --tui

echo [+] Setup complete! Hermes is running in a new window.
echo.
pause
