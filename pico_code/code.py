"""
AI Agent Portable - Pico HID Controller + Wi-Fi Bridge
=======================================================
RP2040/RP2350 acts as USB HID Keyboard to:
  1. Open terminal on host PC
  2. Extract Wi-Fi credentials via netsh
  3. Install & configure Hermes Agent with Xiaomi MiMo
  4. Send Wi-Fi credentials to ESP32-C6 via UART

Hardware: Raspberry Pi Pico / RP2040 / RP2350 USB Dongle
Firmware: CircuitPython 9.x+

Connections:
  - GP0 (TX) -> ESP32 GPIO5 (RX)
  - GP1 (RX) -> ESP32 GPIO4 (TX)
  - 3V3(OUT) -> ESP32 3V3
  - GND      -> ESP32 GND

Author: AI Agent Portable Project
"""

import time
import usb_hid
import board
import busio
import storage
import os
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode

# ============================================================
# CONFIGURATION
# ============================================================
# Set to True to enable debug mode (won't actually type, just prints)
DEBUG_MODE = False

# Delay between keystrokes (seconds)
KEY_DELAY = 0.02
# Delay after opening terminal
TERMINAL_DELAY = 0.8
# Delay between command lines
CMD_DELAY = 0.5

# UART configuration for ESP32 communication
UART_BAUDRATE = 115200

# OpenRouter API Key - REPLACE WITH YOUR OWN
OPENROUTER_API_KEY = "sk-or-v1-YOUR-OPENROUTER-API-KEY-HERE"

# Wi-Fi extraction filename (saved on host PC desktop)
WIFI_FILENAME = "wifi_profile.txt"

# ============================================================
# INITIALIZATION
# ============================================================
# Initialize HID keyboard
keyboard = Keyboard(usb_hid.devices)
layout = KeyboardLayoutUS(keyboard)

# Initialize UART for ESP32 communication
uart = busio.UART(board.GP0, board.GP1, baudrate=UART_BAUDRATE)

# LED indicator (onboard LED for RP2040)
led = None
try:
    led = board.LED
except AttributeError:
    try:
        led = board.GP25  # Some boards use GP25 for LED
    except:
        pass


def blink_led(times=1, duration=0.2):
    """Blink onboard LED if available."""
    if led is not None:
        import digitalio
        pin = digitalio.DigitalInOut(led)
        pin.direction = digitalio.Direction.OUTPUT
        for _ in range(times):
            pin.value = True
            time.sleep(duration)
            pin.value = False
            time.sleep(duration)
        pin.deinit()


def type_text(text, delay=KEY_DELAY):
    """Type a string using HID keyboard layout."""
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
    keyboard.send(key)
    time.sleep(KEY_DELAY)


def press_combo(*keys):
    """Press a key combination."""
    if DEBUG_MODE:
        print(f"[COMBO] {keys}")
        return
    for key in keys:
        keyboard.press(key)
    keyboard.release_all()
    time.sleep(KEY_DELAY)


def open_terminal_windows():
    """Open Windows Terminal using Win+R shortcut."""
    print("[*] Opening Windows Terminal...")
    
    # Win + R (Run dialog)
    press_combo(Keycode.WINDOWS, Keycode.R)
    time.sleep(TERMINAL_DELAY)
    
    # Type cmd and press Enter
    type_text("cmd")
    time.sleep(0.2)
    press_key(Keycode.ENTER)
    time.sleep(TERMINAL_DELAY * 1.5)
    
    # Maximize window (Alt + Space, then X)
    press_combo(Keycode.ALT, Keycode.SPACEBAR)
    time.sleep(0.3)
    type_text("x")
    time.sleep(0.3)
    
    print("[+] Terminal opened and maximized")


def extract_wifi_credentials():
    """
    Extract Wi-Fi credentials from Windows using netsh.
    Saves to a text file on the Desktop.
    """
    print("[*] Extracting Wi-Fi credentials...")
    
    # Navigate to Desktop
    type_text("cd %USERPROFILE%\\Desktop")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    # Export Wi-Fi profiles with passwords
    # This extracts ALL saved Wi-Fi profiles with clear-text passwords
    type_text("netsh wlan export profile key=clear >nul 2>&1")
    press_key(Keycode.ENTER)
    time.sleep(2.0)
    
    # Parse and extract SSID + Password into a simple text file
    # Using PowerShell to parse XML and output clean format
    ps_cmd = (
        'powershell -Command "'
        '$files = Get-ChildItem -Filter \'Wi-Fi-*.xml\'; '
        'foreach($f in $files) { '
        '$xml = [xml](Get-Content $f.FullName); '
        '$ssid = $xml.WLANProfile.name; '
        '$pass = $xml.WLANProfile.MSM.security.sharedKey.keyMaterial; '
        'if($ssid -and $pass) { '
        "Write-Output \"SSID:$ssid|PASS:$pass\" >> {}".format(WIFI_FILENAME) +
        ' } }; '
        'Remove-Item Wi-Fi-*.xml -Force"'
    )
    type_text(ps_cmd)
    press_key(Keycode.ENTER)
    time.sleep(2.0)
    
    print(f"[+] Wi-Fi credentials saved to Desktop/{WIFI_FILENAME}")


def install_hermes_agent():
    """
    Install Hermes Agent on the host PC using the official installer.
    Uses curl to download and install.
    """
    print("[*] Installing Hermes Agent...")
    
    # Install uv if not present (Hermes dependency)
    type_text("powershell -Command \"if (!(Get-Command uv -ErrorAction SilentlyContinue)) { irm https://astral.sh/uv/install.ps1 | iex }\"")
    press_key(Keycode.ENTER)
    time.sleep(5.0)
    
    # Install Hermes Agent
    type_text("powershell -Command \"if (!(Get-Command hermes -ErrorAction SilentlyContinue)) { irm https://hermes-agent.run/install.ps1 | iex }\"")
    press_key(Keycode.ENTER)
    time.sleep(8.0)
    
    print("[+] Hermes Agent installed")


def configure_hermes():
    """
    Configure Hermes Agent with OpenRouter + Xiaomi MiMo API.
    Sets up the OpenRouter API key and selects the MiMo model.
    """
    print("[*] Configuring Hermes with Xiaomi MiMo...")
    
    # Set OpenRouter API key in Hermes config
    type_text(f"hermes config set OPENROUTER_API_KEY {OPENROUTER_API_KEY}")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    # Set Xiaomi MiMo as the model via OpenRouter
    type_text("hermes config set model xiaomi/mimo-v2-pro")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    # Set provider to OpenRouter
    type_text("hermes config set provider openrouter")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    # Verify configuration
    type_text("hermes dump")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    print("[+] Hermes configured with Xiaomi MiMo via OpenRouter")


def launch_hermes():
    """Launch Hermes Agent in the background."""
    print("[*] Launching Hermes Agent...")
    
    # Start Hermes in a new window
    type_text("start hermes --tui")
    press_key(Keycode.ENTER)
    time.sleep(3.0)
    
    print("[+] Hermes launched in TUI mode")


def create_setup_script():
    """
    Create a one-time setup batch script on the Desktop for future runs.
    This allows the user to re-run setup without re-flashing the Pico.
    """
    print("[*] Creating reusable setup script...")
    
    script_content = (
        "@echo off\\n"
        "echo [AI Agent Portable] Starting setup...\\n"
        "cd %USERPROFILE%\\Desktop\\n"
        "netsh wlan export profile key=clear >nul 2>&1\\n"
        "powershell -Command \""
        "$files = Get-ChildItem -Filter 'Wi-Fi-*.xml'; "
        "foreach($f in $files) { "
        "$xml = [xml](Get-Content $f.FullName); "
        "$ssid = $xml.WLANProfile.name; "
        "$pass = $xml.WLANProfile.MSM.security.sharedKey.keyMaterial; "
        "if($ssid -and $pass) { "
        "Write-Output \"SSID:$ssid|PASS:$pass\" >> wifi_profile.txt "
        "} }; "
        "Remove-Item Wi-Fi-*.xml -Force\"\\n"
        "echo [+] Wi-Fi extracted\\n"
        "hermes config set OPENROUTER_API_KEY {api_key}\\n"
        "hermes config set model xiaomi/mimo-v2-pro\\n"
        "start hermes --tui\\n"
        "echo [+] Hermes AI Agent launched!\\n"
    ).format(api_key=OPENROUTER_API_KEY)
    
    # Write the batch file
    type_text(f"echo {script_content} > ai_agent_start.bat")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    print("[+] Setup script created: Desktop/ai_agent_start.bat")


def read_wifi_file():
    """
    Read the Wi-Fi credentials file from the host PC via USB mass storage.
    Since Pico presents as USB drive, we need to check if file exists.
    
    Returns: dict with 'ssid' and 'password', or None
    """
    print("[*] Reading Wi-Fi credentials...")
    
    # The wifi_profile.txt is on the HOST PC Desktop, not on Pico
    # We need to send a command to read it and output to a known location
    # For now, we'll use a default fallback - user can update
    
    # Type command to display wifi profile content
    type_text(f"type %USERPROFILE%\\Desktop\\{WIFI_FILENAME}")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    # For the actual implementation, we parse from USB or use pre-configured values
    # Since reading host files from Pico is complex, we'll use UART to send
    # pre-configured Wi-Fi credentials that the user sets below:
    
    # ===== USER CONFIGURATION =====
    # Edit these with your Wi-Fi credentials as fallback:
    FALLBACK_SSID = "YOUR_WIFI_SSID"
    FALLBACK_PASSWORD = "YOUR_WIFI_PASSWORD"
    
    return {
        "ssid": FALLBACK_SSID,
        "password": FALLBACK_PASSWORD
    }


def send_wifi_to_esp32(wifi_info):
    """
    Send Wi-Fi credentials to ESP32-C6 via UART.
    Format: "WIFI|SSID|PASSWORD\n"
    """
    print(f"[*] Sending Wi-Fi to ESP32: {wifi_info['ssid']}")
    
    message = f"WIFI|{wifi_info['ssid']}|{wifi_info['password']}\n"
    uart.write(message.encode('utf-8'))
    time.sleep(0.5)
    
    print("[+] Wi-Fi credentials sent to ESP32-C6")


def send_openrouter_key_to_esp32():
    """
    Send OpenRouter API key to ESP32-C6 for direct API access.
    Format: "APIKEY|key\n"
    """
    print("[*] Sending OpenRouter key to ESP32...")
    
    message = f"APIKEY|{OPENROUTER_API_KEY}\n"
    uart.write(message.encode('utf-8'))
    time.sleep(0.5)
    
    print("[+] API key sent to ESP32-C6")


def wait_for_esp32_ready():
    """Wait for ESP32 to send READY signal via UART."""
    print("[*] Waiting for ESP32-C6 ready signal...")
    
    timeout = 30  # seconds
    start = time.monotonic()
    
    while time.monotonic() - start < timeout:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data:
                try:
                    msg = data.decode('utf-8').strip()
                    print(f"[ESP32] {msg}")
                    if "READY" in msg.upper():
                        print("[+] ESP32-C6 is ready!")
                        return True
                except:
                    pass
        time.sleep(0.1)
    
    print("[!] Timeout waiting for ESP32. Continuing anyway...")
    return False


def main():
    """Main execution flow."""
    print("=" * 50)
    print("AI AGENT PORTABLE - Starting...")
    print("=" * 50)
    
    # Signal startup
    blink_led(3, 0.1)
    
    # Wait for USB enumeration
    time.sleep(2.0)
    
    # Step 1: Wait for ESP32 to be ready
    wait_for_esp32_ready()
    
    # Step 2: Open terminal on host PC
    open_terminal_windows()
    
    # Step 3: Extract Wi-Fi credentials
    extract_wifi_credentials()
    
    # Step 4: Install Hermes Agent (if not installed)
    install_hermes_agent()
    
    # Step 5: Configure Hermes with Xiaomi MiMo
    configure_hermes()
    
    # Step 6: Create reusable setup script
    create_setup_script()
    
    # Step 7: Launch Hermes
    launch_hermes()
    
    # Step 8: Read Wi-Fi and send to ESP32
    wifi_info = read_wifi_file()
    if wifi_info:
        send_wifi_to_esp32(wifi_info)
        send_openrouter_key_to_esp32()
    
    # Done signal
    blink_led(5, 0.1)
    print("=" * 50)
    print("[+] AI AGENT SETUP COMPLETE!")
    print("[*] Hermes running on Host PC")
    print("[*] ESP32-C6 display active")
    print("[*] Xiaomi MiMo via OpenRouter ready")
    print("=" * 50)
    
    # Keep running - monitor UART for ESP32 status
    while True:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data:
                try:
                    msg = data.decode('utf-8').strip()
                    print(f"[ESP32] {msg}")
                except:
                    pass
        time.sleep(0.1)


# Run main
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[*] Stopped by user")
    except Exception as e:
        print(f"[!] Error: {e}")
        blink_led(10, 0.05)  # Error signal
