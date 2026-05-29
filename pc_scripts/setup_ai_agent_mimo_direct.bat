@echo off
chcp 65001 >nul
cls
echo ========================================
echo   AI AGENT PORTABLE - Windows Setup
echo   DIRECT Xiaomi MiMo API (No OpenRouter)
echo ========================================
echo.

:: XIAOMI MIMO CONFIGURATION - EDIT THESE!
:: Get your API key from: https://platform.xiaomimimo.com/console/api-keys
set "MIMO_API_KEY=sk-YOUR-XIAOMI-MIMO-API-KEY-HERE"
set "MIMO_MODEL=mimo-v2.5-pro"
set "MIMO_BASE_URL=https://api.xiaomimimo.com/v1"

:: WI-FI FALLBACK (if netsh extraction fails)
set "WIFI_SSID=YOUR_WIFI_SSID"
set "WIFI_PASSWORD=YOUR_WIFI_PASSWORD"

echo [*] Starting AI Agent setup with DIRECT Xiaomi MiMo...
echo [*] Model: %MIMO_MODEL%
echo [*] Base URL: %MIMO_BASE_URL%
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

:: Step 2: Fix PowerShell execution policy (required on fresh Windows installs)
echo [*] Setting PowerShell execution policy...
powershell -Command "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force"
echo [+] Execution policy set.
echo.

:: Step 3: Install uv (package manager) if needed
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

:: Step 4: Install Hermes Agent if needed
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

:: Step 5: Configure Hermes with DIRECT Xiaomi MiMo API
echo [*] Configuring Hermes Agent with DIRECT Xiaomi MiMo...
echo     Provider: xiaomi (built-in)
echo     Model: %MIMO_MODEL%
echo     Base URL: %MIMO_BASE_URL%

:: Set MiMo API key (format: sk-xxxxx)
hermes config set MIMO_API_KEY %MIMO_API_KEY%

:: Set provider to xiaomi (Hermes built-in provider)
hermes config set provider xiaomi

:: Set model (e.g., mimo-v2.5-pro)
hermes config set model %MIMO_MODEL%

:: Optional: Set custom base URL (for Token Plan users)
if not "%MIMO_BASE_URL%"=="https://api.xiaomimimo.com/v1" (
    hermes config set MIMO_BASE_URL %MIMO_BASE_URL%
)

echo [+] Hermes configured for DIRECT Xiaomi MiMo.
echo.

:: Step 6: Verify configuration
echo [*] Verifying setup...
hermes dump
echo.

:: Step 7: Launch Hermes in TUI mode
echo [*] Launching Hermes Agent...
echo ========================================
echo   AI AGENT IS READY!
echo   Provider: Xiaomi MiMo (DIRECT)
echo   Model: %MIMO_MODEL%
echo ========================================
echo.
echo Commands:
echo   hermes --tui    - Launch interactive TUI
echo   hermes          - Launch classic CLI
echo   hermes -c       - Continue last session
echo.
echo Type your questions and MiMo will respond!
echo Press Ctrl+C to exit.
echo.

:: Start Hermes TUI
start hermes --tui

echo [+] Setup complete! Hermes is running in a new window.
echo.
pause
