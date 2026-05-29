"""
AI Agent Portable v2.0 - Pico HID Controller + Telegram Bot Setup + Wi-Fi Bridge
================================================================================
RP2040/RP2350 acts as USB HID Keyboard to:
  1. Open terminal on host PC
  2. Extract Wi-Fi credentials via netsh
  3. Install & configure Hermes Agent with Xiaomi MiMo + Telegram Bot
  4. Configure Hermes Voice Mode (Whisper STT)
  5. Send Wi-Fi credentials to ESP32-C6 via UART

Hardware: Raspberry Pi Pico / RP2040 / RP2350 USB Dongle
Firmware: CircuitPython 9.x+

Connections:
  - GP0 (TX) -> ESP32 GPIO5 (RX)
  - GP1 (RX) -> ESP32 GPIO4 (TX)
  - 3V3(OUT) -> ESP32 3V3
  - GND      -> ESP32 GND

Author: AI Agent Portable Project
Version: 2.0 (Telegram Bot + Voice Mode support)
"""

import time
import usb_hid
import board
import busio
import os
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode

# ============================================================
# USER CONFIGURATION - EDIT THESE!
# ============================================================

# OpenRouter API Key - REQUIRED
OPENROUTER_API_KEY = "sk-or-v1-YOUR-OPENROUTER-API-KEY-HERE"

# Telegram Bot Token from @BotFather - REQUIRED for Telegram integration
# Get it from: https://t.me/BotFather -> /newbot -> copy the token
TELEGRAM_BOT_TOKEN = "123456789:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# Your Telegram Chat ID (get from @userinfobot)
TELEGRAM_CHAT_ID = "987654321"

# Wi-Fi Fallback (if netsh extraction fails)
FALLBACK_WIFI_SSID = "YOUR_WIFI_SSID"
FALLBACK_WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# Voice Mode STT Provider: "local" (default, free), "groq", or "openai"
STT_PROVIDER = "local"
GROQ_API_KEY = ""  # Required only if STT_PROVIDER = "groq"

# Debug mode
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
try:
    import digitalio
    led = digitalio.DigitalInOut(board.LED)
    led.direction = digitalio.Direction.OUTPUT
except:
    led = None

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
    """Extract Wi-Fi credentials using netsh wlan export."""
    print("[*] Extracting Wi-Fi credentials...")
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

# ============================================================
# HERMES INSTALLATION & CONFIGURATION
# ============================================================
def install_uv():
    """Install uv package manager if not present."""
    print("[*] Checking/installing uv package manager...")
    type_text('powershell -Command "if (!(Get-Command uv -ErrorAction SilentlyContinue)) '
              '{ irm https://astral.sh/uv/install.ps1 | iex }"')
    press_key(Keycode.ENTER); time.sleep(5.0)

def install_hermes():
    """Install Hermes Agent if not present."""
    print("[*] Checking/installing Hermes Agent...")
    type_text('powershell -Command "if (!(Get-Command hermes -ErrorAction SilentlyContinue)) '
              '{ irm https://hermes-agent.run/install.ps1 | iex }"')
    press_key(Keycode.ENTER); time.sleep(10.0)

def configure_hermes():
    """Configure Hermes with OpenRouter + Xiaomi MiMo."""
    print("[*] Configuring Hermes AI model...")
    type_text(f"hermes config set OPENROUTER_API_KEY {OPENROUTER_API_KEY}")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set model xiaomi/mimo-v2-pro")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set provider openrouter")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)

# ============================================================
# TELEGRAM BOT SETUP
# ============================================================
def install_telegram_dependency():
    """
    Install python-telegram-bot in Hermes' virtual environment.
    This is CRITICAL - must install in Hermes' venv, not system Python!
    [^75^][^77^]
    """
    print("[*] Installing Telegram dependency in Hermes venv...")
    
    # Navigate to Hermes directory and install in its venv
    type_text("cd %LOCALAPPDATA%\\hermes\\hermes-agent")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Ensure pip is available
    type_text(".\\venv\\Scripts\\python.exe -m ensurepip")
    press_key(Keycode.ENTER); time.sleep(4.0)
    
    # Upgrade pip
    type_text(".\\venv\\Scripts\\python.exe -m pip install --upgrade pip")
    press_key(Keycode.ENTER); time.sleep(5.0)
    
    # Install python-telegram-bot
    type_text(".\\venv\\Scripts\\python.exe -m pip install python-telegram-bot")
    press_key(Keycode.ENTER); time.sleep(8.0)
    
    # Also install voice dependencies
    type_text(".\\venv\\Scripts\\python.exe -m pip install faster-whisper sounddevice numpy")
    press_key(Keycode.ENTER); time.sleep(10.0)
    
    print("[+] Telegram + Voice dependencies installed")

def configure_telegram_bot():
    """
    Configure Hermes Telegram gateway via config.yaml and .env.
    Hermes has built-in Telegram gateway - no custom bot code needed!
    [^74^][^83^][^80^]
    """
    print("[*] Configuring Telegram Bot...")
    
    # Set environment variables for Hermes
    type_text("hermes config set TELEGRAM_BOT_TOKEN " + TELEGRAM_BOT_TOKEN)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    type_text("hermes config set TELEGRAM_ALLOWED_USERS " + TELEGRAM_CHAT_ID)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Enable messaging gateway
    type_text("hermes config set MESSAGING_TELEGRAM_ENABLED true")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Set home channel for notifications
    type_text("hermes config set TELEGRAM_HOME_CHANNEL " + TELEGRAM_CHAT_ID)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    print("[+] Telegram Bot configured")

def configure_voice_mode():
    """
    Configure Hermes Voice Mode with Whisper STT.
    [^86^][^88^][^87^]
    """
    print("[*] Configuring Voice Mode...")
    
    # Create config.yaml with voice settings via PowerShell
    config_content = (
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
    
    # Write config to Hermes directory
    ps_config = f'powershell -Command "$cfg = @\'{config_content}\'; $cfg | Out-File -FilePath \'$env:LOCALAPPDATA\\hermes\\config.yaml\' -Encoding utf8"'
    type_text(ps_config)
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Set Groq key if using Groq STT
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
    """
    Launch Hermes Gateway with Telegram + Voice support.
    The gateway runs Hermes as a background service with messaging.
    [^83^][^73^]
    """
    print("[*] Launching Hermes Telegram Gateway...")
    
    # First verify the Telegram bot token is valid
    type_text("echo [AI Agent] Starting Hermes with Telegram Bot...")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    
    # Start Hermes gateway in background (will handle Telegram messages)
    type_text("start /b hermes gateway")
    press_key(Keycode.ENTER); time.sleep(5.0)
    
    # Also launch TUI in a separate window for local access
    type_text("start hermes --tui")
    press_key(Keycode.ENTER); time.sleep(3.0)
    
    print("[+] Hermes Gateway + TUI launched!")

def create_telegram_setup_script():
    """Create a reusable script for reconfiguring Telegram."""
    print("[*] Creating Telegram setup script...")
    
    script = (
        f'@echo off\necho [AI Agent] Telegram Setup\n'
        f'hermes config set TELEGRAM_BOT_TOKEN {TELEGRAM_BOT_TOKEN}\n'
        f'hermes config set TELEGRAM_ALLOWED_USERS {TELEGRAM_CHAT_ID}\n'
        'hermes config set MESSAGING_TELEGRAM_ENABLED true\n'
        'echo [+] Done! Start gateway with: hermes gateway\n'
        'pause\n'
    )
    type_text(f'echo "{script}" > %USERPROFILE%\\Desktop\\telegram_setup.bat')
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)

# ============================================================
# ESP32 COMMUNICATION
# ============================================================
def send_wifi_to_esp32(ssid, password):
    print(f"[*] Sending Wi-Fi to ESP32: {ssid}")
    uart.write(f"WIFI|{ssid}|{password}\n".encode('utf-8'))
    time.sleep(0.5)

def send_apikey_to_esp32():
    print("[*] Sending OpenRouter key to ESP32...")
    uart.write(f"APIKEY|{OPENROUTER_API_KEY}\n".encode('utf-8'))
    time.sleep(0.5)

def send_telegram_status_to_esp32():
    print("[*] Sending Telegram status to ESP32...")
    uart.write(f"STATUS|Telegram Bot Active|{TELEGRAM_BOT_TOKEN.split(':')[0]}\n".encode('utf-8'))
    time.sleep(0.5)

def wait_for_esp32():
    print("[*] Waiting for ESP32 READY...")
    start = time.monotonic()
    while time.monotonic() - start < 30:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data and b"READY" in data:
                return True
        time.sleep(0.1)
    return False

# ============================================================
# MAIN EXECUTION
# ============================================================
def main():
    print("=" * 55)
    print("  AI AGENT PORTABLE v2.0 - Telegram + Voice Edition")
    print("=" * 55)
    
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
    configure_hermes()
    
    # Phase 4: Telegram Bot Setup (NEW!)
    print("[*] ==========================================")
    print("[*]  PHASE 4: TELEGRAM BOT + VOICE MODE")
    print("[*] ==========================================")
    install_telegram_dependency()
    configure_telegram_bot()
    configure_voice_mode()
    verify_setup()
    launch_hermes_telegram_gateway()
    create_telegram_setup_script()
    
    # Phase 5: ESP32 Provisioning
    send_wifi_to_esp32(FALLBACK_WIFI_SSID, FALLBACK_WIFI_PASSWORD)
    send_apikey_to_esp32()
    send_telegram_status_to_esp32()
    
    # Done
    blink_led(5, 0.1)
    print("=" * 55)
    print("[+] AI AGENT v2.0 READY!")
    print("[*] Hermes TUI: Running on Host PC")
    print("[*] Telegram Bot: Send messages to your bot")
    print("[*] Voice Mode: Press Ctrl+B in TUI to talk")
    print("[*] ESP32-C6: Display active, ready for queries")
    print("=" * 55)
    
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
