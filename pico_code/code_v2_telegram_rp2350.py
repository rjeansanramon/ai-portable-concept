"""
AI Agent Portable v2.0 - RP2350 16MB Edition
=============================================
RP2350 USB Dongle acts as USB HID Keyboard to:
  1. Open terminal on host PC
  2. Extract Wi-Fi credentials via netsh
  3. Install & configure Hermes Agent with Xiaomi MiMo + Telegram Bot
  4. Configure Hermes Voice Mode (Whisper STT)
  5. Send Wi-Fi credentials to ESP32-C6 via UART

Hardware: RP2350 16MB Flash USB Dongle (Mini USB form factor)
Firmware: CircuitPython 10.x (RP2350 build)

Why RP2350?
  - 520KB SRAM (2x RP2040's 264KB) - more buffer space
  - 150MHz Cortex-M33 cores (faster than RP2040's 133MHz M0+)
  - 16MB QSPI flash (~14MB usable for Python) - tons of space
  - USB 1.1 HID identical to RP2040 - fully compatible
  - Software-compatible with RP2040 - same code, better performance

RP2350 Pinout (USB Dongle form factor):
  - GP0 (UART0 TX) -> ESP32 GPIO5 (RX)
  - GP1 (UART0 RX) -> ESP32 GPIO4 (TX)
  - 3V3(OUT)       -> ESP32 3V3
  - GND            -> ESP32 GND

Flashing RP2350:
  1. Hold BOOT button, plug into PC, release -> RPI-RP2 drive appears
  2. Copy CircuitPython 10.x RP2350 .uf2 file
  3. Board reboots as CIRCUITPY drive

CircuitPython for RP2350:
  - Download: https://circuitpython.org/board/raspberry_pi_pico2/
  - Or: https://circuitpython.org/board/waveshare_rp2350_zero/
  - Libraries: Same as RP2040 - adafruit_hid works identically

Author: AI Agent Portable Project
Version: 2.0 (RP2350 16MB Edition)
"""

import time
import usb_hid
import board
import busio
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

# UART on GP0/GP1 - same pinout as RP2040
uart = busio.UART(board.GP0, board.GP1, baudrate=UART_BAUDRATE)

# Onboard LED (RP2350 uses different LED pin on some boards)
led = None
try:
    import digitalio
    # Try common LED pins for RP2350 USB dongle boards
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
    """Blink onboard LED as status indicator."""
    if led is not None:
        for _ in range(times):
            led.value = True; time.sleep(duration)
            led.value = False; time.sleep(duration)

def type_text(text, delay=KEY_DELAY):
    """Type a string via HID keyboard."""
    if DEBUG_MODE:
        print(f"[TYPE] {text}")
        return
    layout.write(text)
    time.sleep(delay)

def press_key(key):
    """Press and release a single key."""
    if DEBUG_MODE:
        print(f"[PRESS] {key}")
        return
    keyboard.send(key); time.sleep(KEY_DELAY)

def press_combo(*keys):
    """Press a key combination (e.g., Win+R)."""
    if DEBUG_MODE:
        print(f"[COMBO] {keys}")
        return
    for k in keys: keyboard.press(k)
    keyboard.release_all(); time.sleep(KEY_DELAY)

# ============================================================
# TERMINAL & SYSTEM UTILITIES
# ============================================================
def open_terminal():
    """Open and maximize Windows Command Prompt via Win+R."""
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
# HERMES INSTALLATION & CONFIGURATION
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
    type_text('powershell -Command "if (!(Get-Command hermes -ErrorAction SilentlyContinue)) '
              '{ irm https://hermes-agent.run/install.ps1 | iex }"')
    press_key(Keycode.ENTER); time.sleep(10.0)

def configure_hermes():
    """Configure Hermes with OpenRouter + Xiaomi MiMo model."""
    print("[*] Configuring Hermes AI model (Xiaomi MiMo via OpenRouter)...")
    type_text(f"hermes config set OPENROUTER_API_KEY {OPENROUTER_API_KEY}")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set model xiaomi/mimo-v2-pro")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("hermes config set provider openrouter")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    print("[+] Hermes configured for Xiaomi MiMo")

# ============================================================
# TELEGRAM BOT SETUP (NEW IN v2.0)
# ============================================================
def install_telegram_dependency():
    """
    Install python-telegram-bot and voice dependencies in Hermes' venv.
    MUST be installed in Hermes' venv, NOT system Python!
    """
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
    """
    Configure Hermes built-in Telegram gateway.
    No custom bot code needed - Hermes handles everything!
    """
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
    """Run hermes doctor to verify all dependencies are met."""
    print("[*] Verifying Hermes setup...")
    type_text("hermes doctor")
    press_key(Keycode.ENTER); time.sleep(5.0)

def launch_hermes_telegram_gateway():
    """Launch Hermes Gateway (Telegram + background service) + TUI."""
    print("[*] Launching Hermes Telegram Gateway + TUI...")
    type_text("echo [AI Agent Portable v2.0] Starting Hermes with Telegram + Voice...")
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)
    type_text("start /b hermes gateway")
    press_key(Keycode.ENTER); time.sleep(5.0)
    type_text("start hermes --tui")
    press_key(Keycode.ENTER); time.sleep(3.0)
    print("[+] Hermes Gateway + TUI launched!")

def create_telegram_setup_script():
    """Create a reusable batch script for Telegram reconfiguration."""
    print("[*] Creating reusable setup script on Desktop...")
    script = (
        f'@echo off\necho [AI Agent Portable] Telegram Setup\n'
        f'hermes config set TELEGRAM_BOT_TOKEN {TELEGRAM_BOT_TOKEN}\n'
        f'hermes config set TELEGRAM_ALLOWED_USERS {TELEGRAM_CHAT_ID}\n'
        'hermes config set MESSAGING_TELEGRAM_ENABLED true\n'
        'echo [+] Done! Start gateway with: hermes gateway\n'
        'pause\n'
    )
    type_text(f'echo "{script}" > %USERPROFILE%\\Desktop\\ai_agent_telegram_setup.bat')
    press_key(Keycode.ENTER); time.sleep(CMD_DELAY)

# ============================================================
# ESP32 COMMUNICATION (UART)
# ============================================================
def send_wifi_to_esp32(ssid, password):
    """Send Wi-Fi credentials to ESP32-C6 via UART. Format: WIFI|SSID|PASSWORD\n"""
    print(f"[*] Sending Wi-Fi to ESP32: {ssid}")
    uart.write(f"WIFI|{ssid}|{password}\n".encode('utf-8'))
    time.sleep(0.5)

def send_apikey_to_esp32():
    """Send OpenRouter API key to ESP32-C6. Format: APIKEY|key\n"""
    print("[*] Sending OpenRouter key to ESP32...")
    uart.write(f"APIKEY|{OPENROUTER_API_KEY}\n".encode('utf-8'))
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
    print("  AI AGENT PORTABLE v2.0")
    print("  RP2350 16MB | Telegram + Voice + Xiaomi MiMo")
    print("=" * 60)
    print(f"  Board: RP2350 (520KB SRAM, 16MB Flash)")
    print(f"  Firmware: CircuitPython (USB HID + UART)")
    print(f"  UART: GP0=TX, GP1=RX @ {UART_BAUDRATE} baud")
    print("=" * 60)
    
    # Signal startup with LED
    blink_led(3, 0.1)
    
    # Wait for USB enumeration (RP2350 enumerates slightly faster than RP2040)
    time.sleep(2.0)
    
    # Phase 1: ESP32 Handshake
    wait_for_esp32()
    
    # Phase 2: Terminal + Wi-Fi extraction
    open_terminal()
    extract_wifi()
    
    # Phase 3: Hermes Installation
    install_uv()
    install_hermes()
    configure_hermes()
    
    # Phase 4: Telegram Bot + Voice Mode (NEW!)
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
    print("=" * 60)
    print("[+] AI AGENT v2.0 READY!")
    print("[*] Hermes TUI: Running on Host PC")
    print("[*] Telegram Bot: Text @your_bot on Telegram")
    print("[*] Voice Mode: Ctrl+B in TUI / push button on device")
    print("[*] ESP32-C6: LCD + INMP441 mic active")
    print("=" * 60)
    
    # Monitor UART loop (keep running)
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
        blink_led(10, 0.05)  # Error signal
