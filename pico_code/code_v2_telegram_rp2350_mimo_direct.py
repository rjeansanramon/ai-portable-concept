"""
AI Agent Portable v2.1 - RP2350 16MB | Direct Xiaomi MiMo API (No OpenRouter)
================================================================================
RP2350 USB Dongle acts as USB HID Keyboard to:
  1. Open terminal on host PC
  2. Extract Wi-Fi credentials via netsh
  3. Install & configure Hermes Agent with DIRECT Xiaomi MiMo API
  4. Configure Hermes Voice Mode (Whisper STT)
  5. Send Wi-Fi credentials to ESP32-C6 via UART

HARDWARE: RP2350 16MB Flash USB Dongle (Mini USB form factor)
FIRMWARE: CircuitPython 10.x (RP2350 build)

WHY DIRECT XIAOMI MIMO (NOT OPENROUTER):
  - You have direct API access at platform.xiaomimimo.com/console/api-keys
  - No middleman = lower latency, no extra fees
  - Hermes has built-in "xiaomi" provider support
  - Same OpenAI-compatible API format
  - Auth header: "api-key: sk-xxxxx" (from your MiMo console)

XIAOMI MIMO API (Direct):
  Base URL:  https://api.xiaomimimo.com/v1
  Endpoint:  POST /v1/chat/completions
  Auth:      Header "api-key: YOUR_MIMO_API_KEY"
  Models:    mimo-v2.5-pro | mimo-v2.5 | mimo-v2-flash | mimo-v2-tts
  Format:    OpenAI-compatible (same JSON structure)
  Docs:      https://platform.xiaomimimo.com/docs/en-US/

RP2350 SPECIFICS:
  - 520KB SRAM (2x RP2040) - more buffer space
  - 150MHz Cortex-M33 cores - faster execution
  - 16MB QSPI flash (~14MB usable for Python)
  - USB HID identical to RP2040 - fully compatible
  - Pinout: GP0=TX, GP1=RX (same as RP2040)

CONNECTIONS (UART to ESP32-C6):
  GP0 (UART0 TX) -> ESP32 GPIO5 (RX)
  GP1 (UART0 RX) -> ESP32 GPIO4 (TX)
  3V3(OUT)       -> ESP32 3V3
  GND            -> ESP32 GND

FLASHING RP2350:
  1. Hold BOOT button, plug into PC, release -> RPI-RP2 drive appears
  2. Copy CircuitPython 10.x RP2350 .uf2 file
  3. Board reboots as CIRCUITPY drive
  Download: https://circuitpython.org/board/raspberry_pi_pico2/

Author: AI Agent Portable Project
Version: 2.1 (Direct Xiaomi MiMo - No OpenRouter)
"""

import time
import usb_hid
import board
import busio
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode

# ============================================================
# USER CONFIGURATION - EDIT THESE WITH YOUR CREDENTIALS!
# ============================================================

# XIAOMI MIMO API KEY - REQUIRED
# Get it from: https://platform.xiaomimimo.com/console/api-keys
# Format: sk-xxxxx (starts with "sk-")
MIMO_API_KEY = "sk-YOUR-XIAOMI-MIMO-API-KEY-HERE"

# XIAOMI MIMO MODEL - Choose your model:
#   "mimo-v2.5-pro"  - Most powerful, 1M context, best reasoning (RECOMMENDED)
#   "mimo-v2.5"      - Multimodal (text+image+audio), 262K context
#   "mimo-v2-flash"  - Fastest, lowest latency, good for quick queries
#   "mimo-v2-tts"    - Text-to-speech (for voice replies)
MIMO_MODEL = "mimo-v2.5-pro"

# XIAOMI MIMO BASE URL (only change if using Token Plan or different region)
# Pay-as-you-go (default): https://api.xiaomimimo.com/v1
# Token Plan China:        https://token-plan-cn.xiaomimimo.com/v1
# Token Plan Singapore:    https://token-plan-sgp.xiaomimimo.com/v1
MIMO_BASE_URL = "https://api.xiaomimimo.com/v1"

# TELEGRAM BOT - Get from @BotFather
TELEGRAM_BOT_TOKEN = "123456789:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TELEGRAM_CHAT_ID = "987654321"

# WI-FI FALLBACK (if netsh extraction fails)
FALLBACK_WIFI_SSID = "YOUR_WIFI_SSID"
FALLBACK_WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# VOICE MODE STT PROVIDER: "local" (default, free), "groq", or "openai"
STT_PROVIDER = "local"
GROQ_API_KEY = ""  # Only needed if STT_PROVIDER = "groq"

# DEBUG MODE
DEBUG_MODE = False

# ============================================================
# CONSTANTS
# ============================================================
KEY_DELAY = 0.02
TERMINAL_DELAY = 0.8
CMD_DELAY = 0.5
UART_BAUDRATE = 115200
WIFI_FILENAME = "wifi_profile.txt"

# ============================================================
# INITIALIZATION
# ============================================================
keyboard = Keyboard(usb_hid.devices)
layout = KeyboardLayoutUS(keyboard)
uart = busio.UART(board.GP0, board.GP1, baudrate=UART_BAUDRATE)

# LED
led = None
try:
    import digitalio
    for pin_name in ['LED', 'GP25', 'GP6']:
        try:
            pin_obj = getattr(board, pin_name)
            led = digitalio.DigitalInOut(pin_obj)
            led.direction = digitalio.Direction.OUTPUT
            break
        except:
            continue
except:
    pass

def blink_led(times=1, duration=0.2):
    if led is not None:
        for _ in range(times):
            led.value = True; time.sleep(duration)
            led.value = False; time.sleep(duration)

def type_text(text, delay=KEY_DELAY):
    if DEBUG_MODE:
        print(f"[TYPE] {text}")
        return
    layout.write(text)
    time.sleep(delay)

def press_key(key):
    if DEBUG_MODE:
        print(f"[PRESS] {key}")
        return
    keyboard.send(key); time.sleep(KEY_DELAY)

def press_combo(*keys):
    if DEBUG_MODE:
        print(f"[COMBO] {keys}")
        return
    for k in keys: keyboard.press(k)
    keyboard.release_all(); time.sleep(KEY_DELAY)

# ============================================================
# TERMINAL & SYSTEM UTILITIES
# ============================================================
def open_terminal():
    """Open and maximize Windows Command Prompt."""
    print("[*] Opening terminal...")
    press_combo(Keycode.WINDOWS, Keycode.R)
    time.sleep(TERMINAL_DELAY)
    type_text("cmd"); press_key(Keycode.ENTER)
    time.sleep(TERMINAL_DELAY * 1.5)
    press_combo(Keycode.ALT, Keycode.SPACEBAR)
    time.sleep(0.3); type_text("x"); time.sleep(0.3)

def extract_wifi():
    """Extract Wi-Fi credentials using netsh wlan export profile key=clear."""
    print("[*] Extracting Wi-Fi credentials from host PC...")
    type_text("cd %USERPROFILE%\\Desktop"); press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("netsh wlan export profile key=clear >nul 2>&1")
    press_key(Keycode.ENTER); time.sleep(2.0)
    ps_cmd = (
        'powershell -Command "$files = Get-ChildItem -Filter \'Wi-Fi-*.xml\'; '
        'foreach($f in $files) { '
        '$xml = [xml](Get-Content $f.FullName); '
        '$ssid = $xml.WLANProfile.name; '
        '$pass = $xml.WLANProfile.MSM.security.sharedKey.keyMaterial; '
        'if($ssid -and $pass) { '
        'Write-Output \"SSID:$ssid|PASS:$pass\" >> ' + WIFI_FILENAME +
        ' } }; Remove-Item Wi-Fi-*.xml -Force"'
    )
    type_text(ps_cmd); press_key(Keycode.ENTER); time.sleep(2.0)
    print("[+] Wi-Fi credentials extracted")

# ============================================================
# HERMES INSTALLATION & CONFIGURATION (DIRECT XIAOMI MIMO)
# ============================================================
def install_uv():
    """Install uv package manager (Hermes dependency) if not present."""
    print("[*] Checking/installing uv package manager...")
    type_text('powershell -Command "if (!(Get-Command uv -ErrorAction SilentlyContinue)) '
              '{ irm https://astral.sh/uv/install.ps1 | iex }"')
    press_key(Keycode.ENTER); time.sleep(5.0)

def install_hermes():
    """Install Hermes Agent if not already installed."""
    print("[*] Checking/installing Hermes Agent...")
    # Fix PowerShell execution policy (required on fresh Windows installs)
    type_text('powershell -Command "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force"')
    press_key(Keycode.ENTER); time.sleep(3.0)
    # Install Hermes Agent (Windows uses install.ps1, not install.sh)
    type_text('powershell -Command "if (!(Get-Command hermes -ErrorAction SilentlyContinue)) '
              '{ irm https://hermes-agent.run/install.ps1 | iex }"')
    press_key(Keycode.ENTER); time.sleep(10.0)

def configure_hermes_mimo():
    """
    Configure Hermes with DIRECT Xiaomi MiMo API (NOT OpenRouter).
    
    Hermes has a built-in "xiaomi" provider. We configure it with:
      - provider: xiaomi
      - model: mimo-v2.5-pro (or your chosen model)
      - api_key: your sk-xxxxx key from platform.xiaomimimo.com
    
    Reference: https://platform.xiaomimimo.com/docs/en-US/integration/openclaw
    """
    print("[*] Configuring Hermes with DIRECT Xiaomi MiMo API...")
    print(f"    Model: {MIMO_MODEL}")
    print(f"    Base URL: {MIMO_BASE_URL}")
    
    # Set the Xiaomi MiMo API key
    type_text(f"hermes config set MIMO_API_KEY {MIMO_API_KEY}")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Set provider to xiaomi (built-in provider in Hermes)
    type_text("hermes config set provider xiaomi")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Set the model (e.g., mimo-v2.5-pro)
    type_text(f"hermes config set model {MIMO_MODEL}")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Optional: Set custom base URL (for Token Plan users)
    if MIMO_BASE_URL != "https://api.xiaomimimo.com/v1":
        type_text(f"hermes config set MIMO_BASE_URL {MIMO_BASE_URL}")
        press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    print("[+] Hermes configured for DIRECT Xiaomi MiMo")

# ============================================================
# TELEGRAM BOT SETUP
# ============================================================
def install_telegram_dependency():
    """Install python-telegram-bot and voice dependencies in Hermes' venv."""
    print("[*] Installing Telegram + Voice dependencies in Hermes venv...")
    type_text("cd %LOCALAPPDATA%\\hermes\\hermes-agent")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text(".\\venv\\Scripts\\python.exe -m ensurepip")
    press_key(Keycode.ENTER); time.sleep(4.0)
    type_text(".\\venv\\Scripts\\python.exe -m pip install --upgrade pip")
    press_key(Keycode.ENTER); time.sleep(5.0)
    type_text(".\\venv\\Scripts\\python.exe -m pip install python-telegram-bot")
    press_key(Keycode.ENTER); time.sleep(8.0)
    type_text(".\\venv\\Scripts\\python.exe -m pip install faster-whisper sounddevice numpy")
    press_key(Keycode.ENTER); time.sleep(10.0)
    print("[+] Dependencies installed")

def configure_telegram_bot():
    """Configure Hermes built-in Telegram gateway."""
    print("[*] Configuring Telegram Bot integration...")
    type_text("hermes config set TELEGRAM_BOT_TOKEN " + TELEGRAM_BOT_TOKEN)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set TELEGRAM_ALLOWED_USERS " + TELEGRAM_CHAT_ID)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set MESSAGING_TELEGRAM_ENABLED true")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set TELEGRAM_HOME_CHANNEL " + TELEGRAM_CHAT_ID)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    print("[+] Telegram Bot configured")

def configure_voice_mode():
    """Configure Hermes Voice Mode with Whisper STT + Edge TTS."""
    print("[*] Configuring Voice Mode...")
    config_yaml = (
        'stt:\n'
        '  enabled: true\n'
        f'  provider: "{STT_PROVIDER}"\n'
        '  local:\n'
        '    model: "base"\n'
        '  language: auto\n'
        '\n'
        'voice:\n'
        '  record_key: "ctrl+b"\n'
        '  max_recording_seconds: 120\n'
        '  auto_tts: true\n'
        '  beep_enabled: true\n'
        '  silence_threshold: 200\n'
        '  silence_duration: 3.0\n'
        '\n'
        'tts:\n'
        '  provider: "edge"\n'
        '  edge:\n'
        '    voice: "en-US-AriaNeural"\n'
        '\n'
        'display:\n'
        '  tool_progress: new\n'
    )
    ps_config = f'powershell -Command "$cfg = @\'{config_yaml}\'; $cfg | Out-File -FilePath \'$env:LOCALAPPDATA\\hermes\\config.yaml\' -Encoding utf8"'
    type_text(ps_config); press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    if STT_PROVIDER == "groq" and GROQ_API_KEY:
        type_text(f"hermes config set GROQ_API_KEY {GROQ_API_KEY}")
        press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    print("[+] Voice Mode configured")

def verify_setup():
    """Run hermes doctor to verify all dependencies."""
    print("[*] Verifying Hermes setup...")
    type_text("hermes doctor")
    press_key(Keycode.ENTER); time.sleep(5.0)

def launch_hermes_telegram_gateway():
    """Launch Hermes Gateway + TUI."""
    print("[*] Launching Hermes Telegram Gateway + TUI...")
    type_text("echo [AI Agent Portable v2.1] Direct Xiaomi MiMo + Telegram + Voice")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("start /b hermes gateway")
    press_key(Keycode.ENTER); time.sleep(5.0)
    type_text("start hermes --tui")
    press_key(Keycode.ENTER); time.sleep(3.0)
    print("[+] Hermes Gateway + TUI launched!")

def create_setup_script():
    """Create a reusable batch script for reconfiguring."""
    print("[*] Creating setup script on Desktop...")
    script = (
        f'@echo off\necho [AI Agent Portable] MiMo Direct Setup\n'
        f'hermes config set MIMO_API_KEY {MIMO_API_KEY}\n'
        f'hermes config set model {MIMO_MODEL}\n'
        'hermes config set provider xiaomi\n'
        f'hermes config set TELEGRAM_BOT_TOKEN {TELEGRAM_BOT_TOKEN}\n'
        'hermes config set MESSAGING_TELEGRAM_ENABLED true\n'
        'echo [+] Done! Start: hermes gateway\n'
        'pause\n'
    )
    type_text(f'echo "{script}" > %USERPROFILE%\\Desktop\\ai_agent_mimo_setup.bat')
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)

# ============================================================
# ESP32 COMMUNICATION (UART)
# ============================================================
def send_wifi_to_esp32(ssid, password):
    """Send Wi-Fi credentials to ESP32-C6 via UART."""
    print(f"[*] Sending Wi-Fi to ESP32: {ssid}")
    uart.write(f"WIFI|{ssid}|{password}\n".encode('utf-8'))
    time.sleep(0.5)

def send_mimo_key_to_esp32():
    """Send Xiaomi MiMo API key to ESP32-C6 for direct API calls."""
    print("[*] Sending MiMo API key to ESP32...")
    uart.write(f"APIKEY|{MIMO_API_KEY}\n".encode('utf-8'))
    time.sleep(0.5)

def send_mimo_config_to_esp32():
    """Send MiMo model and base URL config to ESP32."""
    print("[*] Sending MiMo config to ESP32...")
    uart.write(f"MIMOCFG|{MIMO_MODEL}|{MIMO_BASE_URL}\n".encode('utf-8'))
    time.sleep(0.5)

def send_telegram_status_to_esp32():
    """Send Telegram status to ESP32 for display."""
    print("[*] Sending Telegram status to ESP32 LCD...")
    bot_id = TELEGRAM_BOT_TOKEN.split(':')[0] if ':' in TELEGRAM_BOT_TOKEN else "N/A"
    uart.write(f"STATUS|Telegram Bot Active|Bot:{bot_id}\n".encode('utf-8'))
    time.sleep(0.5)

def wait_for_esp32():
    """Wait for ESP32 to send READY signal via UART."""
    print("[*] Waiting for ESP32-C6 READY signal...")
    start = time.monotonic()
    while time.monotonic() - start < 30:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data and b"READY" in data:
                print("[+] ESP32-C6 is ready!")
                return True
        time.sleep(0.1)
    print("[!] Timeout waiting for ESP32. Continuing anyway...")
    return False

# ============================================================
# MAIN EXECUTION
# ============================================================
def main():
    print("=" * 60)
    print("  AI AGENT PORTABLE v2.1")
    print("  RP2350 16MB | Direct Xiaomi MiMo API | No OpenRouter")
    print("=" * 60)
    print(f"  Board: RP2350 (520KB SRAM, 16MB Flash)")
    print(f"  AI Provider: Xiaomi MiMo (DIRECT)")
    print(f"  Model: {MIMO_MODEL}")
    print(f"  Base URL: {MIMO_BASE_URL}")
    print(f"  Telegram: Enabled")
    print(f"  Voice Mode: Enabled")
    print("=" * 60)
    
    blink_led(3, 0.1)
    time.sleep(2.0)
    
    # Phase 1: ESP32 Handshake
    wait_for_esp32()
    
    # Phase 2: Terminal + Wi-Fi
    open_terminal()
    extract_wifi()
    
    # Phase 3: Hermes Installation
    install_uv()
    install_hermes()
    configure_hermes_mimo()  # <-- DIRECT Xiaomi MiMo (not OpenRouter!)
    
    # Phase 4: Telegram + Voice
    print("[*] ==========================================")
    print("[*]  PHASE 4: TELEGRAM BOT + VOICE MODE")
    print("[*] ==========================================")
    install_telegram_dependency()
    configure_telegram_bot()
    configure_voice_mode()
    verify_setup()
    launch_hermes_telegram_gateway()
    create_setup_script()
    
    # Phase 5: ESP32 Provisioning
    send_wifi_to_esp32(FALLBACK_WIFI_SSID, FALLBACK_WIFI_PASSWORD)
    send_mimo_key_to_esp32()
    send_mimo_config_to_esp32()
    send_telegram_status_to_esp32()
    
    # Done
    blink_led(5, 0.1)
    print("=" * 60)
    print("[+] AI AGENT v2.1 READY!")
    print("[*] Hermes TUI: Running on Host PC")
    print("[*] AI Model: Xiaomi MiMo (DIRECT)")
    print("[*]     Model:", MIMO_MODEL)
    print("[*]     Base URL:", MIMO_BASE_URL)
    print("[*] Telegram Bot: Text @your_bot")
    print("[*] Voice Mode: Ctrl+B in TUI / push button on device")
    print("[*] ESP32-C6: LCD + INMP441 mic active")
    print("=" * 60)
    
    # Monitor UART
    while True:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data:
                try:
                    print(f"[ESP32] {data.decode('utf-8').strip()}")
                except:
                    pass
        time.sleep(0.1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[*] Stopped by user")
    except Exception as e:
        print(f"[!] Error: {e}")
        blink_led(10, 0.05)
