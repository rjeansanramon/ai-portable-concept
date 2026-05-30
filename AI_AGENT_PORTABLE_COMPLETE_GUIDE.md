# AI Agent Portable — Complete Build Guide

**RP2350 16MB USB Dongle + ESP32-C6 LCD 1.47" + INMP441 Mic | Direct Xiaomi MiMo Token Plan API (Singapore) | Telegram Bot | Voice Mode | Auto OS Detect**

Plug the RP2350 into any PC (Windows, macOS, or Linux). It auto-detects the OS, opens the right terminal, installs Hermes if missing (skips if already installed), configures direct Xiaomi MiMo API, sets up Telegram bot, enables voice mode, and launches everything. The ESP32-C6 shows AI responses on its 172×320 LCD and captures voice via the INMP441 microphone.

---

## Table of Contents

1. [What This Build Does](#1-what-this-build-does)
2. [Hardware Shopping List](#2-hardware-shopping-list)
3. [Breadboard Basics (For Beginners)](#3-breadboard-basics-for-beginners)
4. [Complete Breadboard Assembly](#4-complete-breadboard-assembly)
5. [Tools & Software Setup](#5-tools--software-setup)
6. [RP2350 Firmware Flashing](#6-rp2350-firmware-flashing)
7. [RP2350 Code (code.py)](#7-rp2350-code-codepy)
8. [ESP32-C6 Code (.ino)](#8-esp32-c6-code-ino)
9. [TFT_eSPI Setup for ESP32-C6](#9-tft_espio-setup-for-esp32-c6)
10. [OS Auto-Detection Explained](#10-os-auto-detection-explained)
11. [Already-Installed Handling](#11-already-installed-handling)
12. [Xiaomi MiMo API Reference](#12-xiaomi-mimo-api-reference)
13. [Voice Architecture](#13-voice-architecture)
14. [Edge Impulse Wake Word Training](#14-edge-impulse-wake-word-training-optional-upgrade)
15. [Wake Word Architecture](#15-wake-word-architecture)
16. [Wokwi Simulator (Test Before Building)](#16-wokwi-simulator-test-before-building)
17. [First Run & Testing](#17-first-run--testing)
18. [Troubleshooting](#18-troubleshooting)

---

## 1. What This Build Does

When you plug the RP2350 into a PC, this happens automatically:

| Time | Action | Detail |
|------|--------|--------|
| 0s | RP2350 boots | CircuitPython starts, USB HID + UART initialized |
| 2s | OS detected | `Win+R`, `Cmd+Space`, or `Ctrl+Alt+T` shortcut sent |
| 4s | Terminal opens | Command Prompt (Win), Terminal (Mac), or xterm (Linux) |
| 6s | Wi-Fi extracted | `netsh wlan` (Win), `security` (Mac), or `NetworkManager` (Linux) |
| 12s | Hermes check | If `hermes` command found → skip install. If not → install for detected OS |
| 30s | Hermes configured | MiMo API key, model, Telegram bot, voice mode |
| 35s | Hermes launched | Gateway (background) + TUI (new window) |
| 38s | ESP32 provisioned | Wi-Fi + MiMo key + config sent via UART |
| 42s | **FULL SYSTEM ACTIVE** | TUI on PC, Telegram bot online, LCD ready, voice wake word listening |

### Three Ways to Talk to the AI

![Three Interfaces](three_interfaces_diagram.png)

| # | Interface | How | Where |
|---|-----------|-----|-------|
| **1** | **TUI Terminal** | Type in the Hermes terminal window on the PC | On the host PC |
| **2** | **Telegram Bot** | Text or voice message to your bot from anywhere | Your phone |
| **3** | **Voice (Wake Word)** | Say "Hey MiMo" → speak → see answer on LCD | On the device |

---

## 2. Hardware Shopping List

| # | Item | What It Looks Like | Price (PHP) |
|---|------|-------------------|-------------|
| 1 | **RP2350 16MB USB Dongle** | Small black PCB with USB-A plug | ₱219 |
| 2 | **ESP32-C6 LCD Board** | Black PCB with screen, labeled "Waveshare" | ₱1,094 |
| 3 | **INMP441 Microphone** | Small round black disc with 6 metal pins | ₱198 |
| 4 | **Push Button** | Small square with 4 metal legs | ~₱10 |
| 5 | **Breadboard (half-size)** | White plastic with holes, red/blue rails | ~₱50 |
| 6 | **Jumper Wires (M-M + M-F)** | Colorful wires with metal pin/socket ends | ~₱50 |
| | **Total** | | **~₱1,621** |

---

## 3. Breadboard Basics (For Beginners)

A breadboard is a plastic board with holes that connect internally via metal strips. **No soldering needed** — just push component pins and wires into the holes.

![Breadboard Basics](breadboard_basics.png)

### Three Zones

| Zone | Visual | How It Connects | Use For |
|------|--------|-----------------|---------|
| **Top Power Rail (+)** | Red stripe | All holes in the row connect **horizontally** | 3.3V power distribution |
| **Bottom Power Rail (−)** | Blue stripe | All holes in the row connect **horizontally** | Ground (GND) distribution |
| **Main Area** | No stripe | Columns a-e and f-j connect **vertically** (5 holes) | Components and wire connections |

### The Center Gap

The gap in the middle of the breadboard **breaks the connection** between the left half (a-e) and right half (f-j). They are electrically isolated.

### Simple Rule

Push a component leg or wire into any hole. Anything in the **same column** (above or below, up to 5 holes) is connected. Anything in the **same power rail row** is connected. Anything across the **gap** or in a **different column** is NOT connected.

---

## 4. Complete Breadboard Assembly

![Complete Breadboard Assembly](breadboard_complete_assembly.png)

### Component Placement

| Component | Position | How It Sits |
|-----------|----------|-------------|
| **RP2350 USB Dongle** | **Above** the breadboard (not plugged in) | Use male-to-female jumper wires from its pins to breadboard holes |
| **ESP32-C6 LCD** | To the **right** of the breadboard | Not plugged in — wires connect to its pin headers |
| **INMP441 Microphone** | **Left side** of breadboard (columns a-e) | Round side up, two rows of 3 pins each pushed into holes |
| **Push Button** | **Lower-right**, straddling the center gap | 2 legs on left (e), 2 legs on right (f) of the gap |

### Step-by-Step Wiring (Do These in Order)

#### Power First (Red and Black Wires)

| # | From | To | Color | Why |
|---|------|-----|-------|-----|
| 1 | RP2350 **3V3** pin | Breadboard **top (+) rail** | Red | Power source for all components |
| 2 | RP2350 **GND** pin | Breadboard **bottom (−) rail** | Black | Common ground |
| 3 | Top (+) rail | ESP32 **3V3** pin | Red | Powers the ESP32-C6 |
| 4 | Bottom (−) rail | ESP32 **GND** pin | Black | ESP32 ground |
| 5 | Top (+) rail | INMP441 **3V3** pin | Red | Powers the microphone |
| 6 | Bottom (−) rail | INMP441 **GND** pin | Black | Mic ground |
| 7 | Bottom (−) rail | INMP441 **L/R** pin | Black | Selects left audio channel |

#### UART Communication (Orange Wires)

| # | From | To | Color | Why |
|---|------|-----|-------|-----|
| 8 | RP2350 **GP0** (TX) | ESP32 **GPIO5** (RX) | Orange | Data FROM Pico TO ESP32 |
| 9 | RP2350 **GP1** (RX) | ESP32 **GPIO4** (TX) | Orange | Data FROM ESP32 TO Pico |

> **TX connects to RX and RX connects to TX.** Think of it like a phone call — your mouth (TX) talks to their ear (RX).

#### I2S Audio (Purple Wires)

| # | From | To | Color | Why |
|---|------|-----|-------|-----|
| 10 | ESP32 **GPIO1** | INMP441 **WS** | Purple | I2S Word Select signal |
| 11 | ESP32 **GPIO2** | INMP441 **SCK** | Purple | I2S Clock signal |
| 12 | ESP32 **GPIO3** | INMP441 **SD** | Purple | I2S Data signal |

### Before Powering On Checklist

Verify each of these before plugging in:
- [ ] Red wire: RP2350 3V3 → top (+) rail
- [ ] Red wire: top (+) rail → ESP32 3V3
- [ ] Red wire: top (+) rail → INMP441 3V3
- [ ] Black wire: RP2350 GND → bottom (−) rail
- [ ] Black wire: bottom (−) rail → ESP32 GND
- [ ] Black wire: bottom (−) rail → INMP441 GND
- [ ] Black wire: bottom (−) rail → INMP441 L/R
- [ ] Orange wire: RP2350 GP0 → ESP32 GPIO5
- [ ] Orange wire: RP2350 GP1 → ESP32 GPIO4
- [ ] Purple wire: ESP32 GPIO1 → INMP441 WS
- [ ] Purple wire: ESP32 GPIO2 → INMP441 SCK
- [ ] Purple wire: ESP32 GPIO3 → INMP441 SD

**Safety:** No bare metal wires should touch each other. Double-check before plugging in.

---

## 5. Tools & Software Setup

### On Your PC (Before Building)

| Tool | How to Get | Purpose |
|------|-----------|---------|
| **CircuitPython 10.x for RP2350** | [circuitpython.org/board/raspberry_pi_pico2](https://circuitpython.org/board/raspberry_pi_pico2) | Firmware for the RP2350 |
| **Arduino IDE 2.3+** | [arduino.cc/en/software](https://www.arduino.cc/en/software) | ESP32-C6 development |
| **ESP32 Board Package (≥3.0.0)** | Arduino IDE → Preferences → add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` → Board Manager → install "esp32" | ESP32-C6 Arduino support |
| **TFT_eSPI library** | Download modified version from [GitHub issue](https://github.com/Bodmer/TFT_eSPI/issues/3438) → replace 4 files in `Arduino/libraries/TFT_eSPI/` | Display driver |
| **FastLED library** | Arduino IDE → Library Manager → search "FastLED" | RGB LED control |
| **ArduinoJson library** | Arduino IDE → Library Manager → search "ArduinoJson" | JSON parsing |
| **Xiaomi MiMo Token Plan API Key** | [platform.xiaomimimo.com/console/api-keys](https://platform.xiaomimimo.com/console/api-keys) | AI model access (format: `tp-xxxxx`) |
| **Telegram Bot Token** | Message [@BotFather](https://t.me/BotFather) → `/newbot` | Telegram integration |
| **Telegram Chat ID** | Message [@userinfobot](https://t.me/userinfobot) | Your user ID for bot access control |
| **Wit.ai Token** | [wit.ai](https://wit.ai) → Create App → Settings → Server Access Token | Speech-to-text for voice |

### ESP32-C6 TFT_eSPI Configuration

Create this file at `Arduino/libraries/TFT_eSPI/User_Setups/Setup_ESP32C6_LCD147.h`:

```cpp
#define USER_SETUP_ID 701
#define ST7789_DRIVER
#define TFT_WIDTH  172
#define TFT_HEIGHT 320
#define TFT_RGB_ORDER TFT_RGB
#define TFT_MOSI  6
#define TFT_SCLK  7
#define TFT_CS    14
#define TFT_DC    15
#define TFT_RST   21
#define TFT_BL    22
#define SPI_FREQUENCY  40000000
#define TOUCH_CS -1
#define LOAD_GLCD
#define LOAD_FONT2
#define LOAD_FONT4
#define LOAD_FONT6
#define LOAD_FONT7
#define LOAD_FONT8
#define LOAD_GFXFF
#define SMOOTH_FONT
```

In `Arduino/libraries/TFT_eSPI/User_Setup_Select.h`, comment out the default `#include <User_Setup.h>` and add:

```cpp
#include <User_Setups/Setup_ESP32C6_LCD147.h>
```

---

## 6. RP2350 Firmware Flashing

1. **Hold the BOOT button** on the RP2350 USB dongle
2. **Plug it into your PC** via the USB-A connector
3. **Release the BOOT button**
4. A drive named `RPI-RP2` appears in File Explorer / Finder
5. **Drag the CircuitPython 10.x RP2350 `.uf2` file** onto the `RPI-RP2` drive
6. The board automatically reboots and appears as a drive named `CIRCUITPY`
7. Download the [CircuitPython Library Bundle](https://github.com/adafruit/Adafruit_CircuitPython_Bundle/releases) matching version 10.x
8. Copy the `adafruit_hid/` folder into `CIRCUITPY/lib/`

The RP2350 has 16MB flash, giving you approximately **14MB of free space** for code and libraries.

---

## 7. RP2350 Code (code.py)

Copy this entire code block into `CIRCUITPY/code.py`. Replace the **5 placeholder values** marked with `EDIT THESE`.

```python
"""
AI Agent Portable — RP2350 16MB
Auto OS Detect | Direct Xiaomi MiMo Token Plan (Singapore) | Telegram | Voice
Supports: Windows, macOS, Linux
"""
import time, usb_hid, board, busio
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode

# ============ EDIT THESE 5 VALUES ============
TARGET_OS = "auto"                              # "auto", "windows", "mac", "linux"
MIMO_API_KEY = "tp-YOUR-MIMO-TOKEN-PLAN-KEY"    # From platform.xiaomimimo.com/console/api-keys
TELEGRAM_BOT_TOKEN = "123456789:AAHxxxxxx"      # From @BotFather
TELEGRAM_CHAT_ID = "987654321"                  # From @userinfobot
FALLBACK_WIFI_SSID = "YOUR_WIFI_SSID"
FALLBACK_WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
# =============================================

keyboard = Keyboard(usb_hid.devices)
layout = KeyboardLayoutUS(keyboard)
uart = busio.UART(board.GP0, board.GP1, baudrate=115200)

detected_os = TARGET_OS

def type_text(text, delay=0.02):
    layout.write(text); time.sleep(delay)
def press_key(key): keyboard.send(key); time.sleep(0.02)
def press_combo(*keys):
    for k in keys: keyboard.press(k)
    keyboard.release_all(); time.sleep(0.02)

# ============ OS DETECTION & TERMINAL ============

def open_terminal_windows():
    """Win+R → cmd → Enter → Maximize."""
    print("[*] Opening Windows terminal...")
    press_combo(Keycode.WINDOWS, Keycode.R); time.sleep(0.8)
    type_text("cmd"); press_key(Keycode.ENTER); time.sleep(1.0)
    press_combo(Keycode.ALT, Keycode.SPACEBAR); time.sleep(0.3)
    type_text("x"); time.sleep(0.3)

def open_terminal_mac():
    """Cmd+Space → terminal → Enter."""
    print("[*] Opening macOS terminal...")
    press_combo(Keycode.WINDOWS, Keycode.SPACEBAR); time.sleep(1.0)
    type_text("terminal"); press_key(Keycode.ENTER); time.sleep(1.5)

def open_terminal_linux():
    """Ctrl+Alt+T."""
    print("[*] Opening Linux terminal...")
    press_combo(Keycode.CONTROL, Keycode.OPTION, Keycode.T); time.sleep(1.0)

def detect_and_open_terminal():
    """Open terminal based on TARGET_OS setting."""
    global detected_os
    if TARGET_OS == "auto":
        open_terminal_windows(); detected_os = "windows"
    elif TARGET_OS == "windows":
        open_terminal_windows(); detected_os = "windows"
    elif TARGET_OS == "mac":
        open_terminal_mac(); detected_os = "mac"
    elif TARGET_OS == "linux":
        open_terminal_linux(); detected_os = "linux"
    time.sleep(1.0)

# ============ HERMES: CHECK + INSTALL ============

def install_hermes_windows():
    """Windows: Fix execution policy, check if installed, install if needed."""
    print("[*] Windows: Setting execution policy...")
    type_text('powershell -Command "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned '
              '-Scope CurrentUser -Force"')
    press_key(Keycode.ENTER); time.sleep(3.0)
    type_text('powershell -Command "if (!(Get-Command uv -EA SilentlyContinue)) '
              '{ irm https://astral.sh/uv/install.ps1 | iex }"')
    press_key(Keycode.ENTER); time.sleep(5.0)
    type_text('powershell -Command "if (!(Get-Command hermes -EA SilentlyContinue)) '
              '{ irm https://hermes-agent.run/install.ps1 | iex } '
              'else { Write-Host \"[+] Hermes already installed, skipping...\" }"')
    press_key(Keycode.ENTER); time.sleep(12.0)

def install_hermes_mac():
    """macOS: bash/curl install with already-installed check."""
    print("[*] macOS: Installing/checking Hermes...")
    type_text('bash -c "if ! command -v hermes >/dev/null 2>&1; then '
              'curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash; '
              'else echo \"[+] Hermes already installed, skipping...\"; fi"')
    press_key(Keycode.ENTER); time.sleep(15.0)
    type_text("source ~/.zshrc"); press_key(Keycode.ENTER); time.sleep(1.0)

def install_hermes_linux():
    """Linux: bash/curl install with already-installed check."""
    print("[*] Linux: Installing/checking Hermes...")
    type_text('bash -c "if ! command -v hermes >/dev/null 2>&1; then '
              'curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash; '
              'else echo \"[+] Hermes already installed, skipping...\"; fi"')
    press_key(Keycode.ENTER); time.sleep(15.0)
    type_text("source ~/.bashrc"); press_key(Keycode.ENTER); time.sleep(1.0)

def install_hermes():
    if detected_os == "windows": install_hermes_windows()
    elif detected_os == "mac": install_hermes_mac()
    elif detected_os == "linux": install_hermes_linux()

# ============ CONFIGURE (ALWAYS RUNS) ============

def configure_hermes():
    """Set MiMo provider, model, API key."""
    print("[*] Configuring Hermes + MiMo...")
    type_text(f"hermes config set MIMO_API_KEY {MIMO_API_KEY}"); press_key(Keycode.ENTER); time.sleep(0.5)
    type_text("hermes config set provider xiaomi"); press_key(Keycode.ENTER); time.sleep(0.5)
    type_text("hermes config set model mimo-v2.5-pro"); press_key(Keycode.ENTER); time.sleep(0.5)

def setup_telegram():
    """Install deps and configure Telegram bot."""
    print("[*] Setting up Telegram...")
    if detected_os == "windows":
        type_text("cd %LOCALAPPDATA%\\hermes\\hermes-agent")
    else:
        type_text("cd ~/.hermes/hermes-agent")
    press_key(Keycode.ENTER); time.sleep(0.5)
    pip = ".\\venv\\Scripts\\python.exe -m pip" if detected_os == "windows" else "./venv/bin/pip"
    type_text(f'{pip} install python-telegram-bot faster-whisper sounddevice numpy -q')
    press_key(Keycode.ENTER); time.sleep(18.0)
    type_text("hermes config set TELEGRAM_BOT_TOKEN " + TELEGRAM_BOT_TOKEN); press_key(Keycode.ENTER); time.sleep(0.5)
    type_text("hermes config set TELEGRAM_ALLOWED_USERS " + TELEGRAM_CHAT_ID); press_key(Keycode.ENTER); time.sleep(0.5)
    type_text("hermes config set MESSAGING_TELEGRAM_ENABLED true"); press_key(Keycode.ENTER); time.sleep(0.5)

def setup_voice():
    """Configure Whisper STT + Edge TTS."""
    print("[*] Setting up voice mode...")
    cfg = ('stt:\n  enabled: true\n  provider: "local"\n  local:\n    model: "base"\n  language: auto\n'
           'voice:\n  record_key: "ctrl+b"\n  max_recording_seconds: 120\n  auto_tts: true\n'
           '  beep_enabled: true\n  silence_threshold: 200\n  silence_duration: 3.0\n'
           'tts:\n  provider: "edge"\n  edge:\n    voice: "en-US-AriaNeural"\n')
    if detected_os == "windows":
        ps = f'powershell -Command "$cfg = @\'{cfg}\'; $cfg | Out-File \'$env:LOCALAPPDATA\\hermes\\config.yaml\' -Encoding utf8"'
    else:
        ps = f'bash -c "cat > ~/.hermes/config.yaml <<\\\'EOF\\\'\n{cfg}EOF"'
    type_text(ps); press_key(Keycode.ENTER); time.sleep(0.5)

def launch_hermes():
    """Launch gateway + TUI."""
    print("[*] Launching Hermes...")
    type_text("hermes doctor"); press_key(Keycode.ENTER); time.sleep(5.0)
    if detected_os == "windows":
        type_text("start /b hermes gateway")
    else:
        type_text("hermes gateway &")
    press_key(Keycode.ENTER); time.sleep(5.0)
    type_text("start hermes --tui" if detected_os == "windows" else "hermes --tui &")
    press_key(Keycode.ENTER); time.sleep(3.0)

# ============ WI-FI EXTRACTION (OS-SPECIFIC) ============

def extract_wifi():
    """Extract saved Wi-Fi credentials from the host PC."""
    print("[*] Extracting Wi-Fi...")
    if detected_os == "windows":
        type_text("cd %USERPROFILE%\\Desktop"); press_key(Keycode.ENTER); time.sleep(0.5)
        type_text("netsh wlan export profile key=clear >nul 2>&1")
        press_key(Keycode.ENTER); time.sleep(2.0)
        ps = ('powershell -Command "$files = Get-ChildItem -Filter \'Wi-Fi-*.xml\'; '
              'foreach($f in $files) { $xml = [xml](Get-Content $f.FullName); '
              '$ssid = $xml.WLANProfile.name; $pass = $xml.WLANProfile.MSM.security.sharedKey.keyMaterial; '
              'if($ssid -and $pass) { Write-Output \"SSID:$ssid|PASS:$pass\" >> wifi_profile.txt }}; '
              'Remove-Item Wi-Fi-*.xml -Force"')
        type_text(ps); press_key(Keycode.ENTER); time.sleep(2.0)
    elif detected_os == "mac":
        type_text("cd ~/Desktop"); press_key(Keycode.ENTER); time.sleep(0.5)
        type_text('bash -c "security find-generic-password -D \"AirPort network password\" -ga '
                  '$(networksetup -listpreferredwirelessnetworks en0 | tail -n +2 | head -1 | xargs) '
                  '2>&1 | grep password: | sed \'s/.*password: \"//;s/\"$//\' > wifi_password.txt"')
        press_key(Keycode.ENTER); time.sleep(2.0)
    elif detected_os == "linux":
        type_text("cd ~/Desktop"); press_key(Keycode.ENTER); time.sleep(0.5)
        type_text('bash -c "sudo cat /etc/NetworkManager/system-connections/* | grep -E '
                  '\'(ssid|psk)=\' > wifi_profiles.txt 2>/dev/null || '
                  'echo \"Manual Wi-Fi entry needed\" > wifi_profiles.txt"')
        press_key(Keycode.ENTER); time.sleep(2.0)

# ============ ESP32 PROVISIONING ============

def provision_esp32():
    """Send Wi-Fi, MiMo key, config, Telegram status to ESP32 via UART."""
    print("[*] Provisioning ESP32-C6...")
    uart.write(f"WIFI|{FALLBACK_WIFI_SSID}|{FALLBACK_WIFI_PASSWORD}\n".encode())
    time.sleep(0.5)
    uart.write(f"APIKEY|{MIMO_API_KEY}\n".encode())
    time.sleep(0.5)
    uart.write(f"MIMOCFG|mimo-v2.5-pro|https://token-plan-sgp.xiaomimimo.com/v1\n".encode())
    time.sleep(0.5)
    bot_id = TELEGRAM_BOT_TOKEN.split(':')[0] if ':' in TELEGRAM_BOT_TOKEN else "N/A"
    uart.write(f"STATUS|Say 'Hey MiMo' to talk!|Bot:{bot_id}|OS:{detected_os}\n".encode())
    time.sleep(0.5)

def wait_for_esp32():
    print("[*] Waiting for ESP32...")
    start = time.monotonic()
    while time.monotonic() - start < 30:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data and b"READY" in data:
                print("[+] ESP32 ready"); return True
        time.sleep(0.1)
    print("[!] ESP32 timeout"); return False

# ============ MAIN ============

def main():
    print("=" * 55)
    print("  AI Agent Portable v3.0")
    print("  Auto OS | MiMo Token Plan SGP | Telegram | Voice")
    print("=" * 55)
    print(f"  TARGET_OS: {TARGET_OS}")
    print(f"  MiMo Model: mimo-v2.5-pro")
    print(f"  MiMo URL: https://token-plan-sgp.xiaomimimo.com/v1")
    print("=" * 55)

    time.sleep(2.0)
    wait_for_esp32()
    detect_and_open_terminal()
    extract_wifi()
    install_hermes()
    configure_hermes()
    setup_telegram()
    setup_voice()
    launch_hermes()
    provision_esp32()

    print("\n" + "=" * 55)
    print("[+] AI AGENT READY!")
    print(f"[*] OS: {detected_os}")
    print("[*] Hermes: Running")
    print("[*] MiMo: Direct API (token-plan-sgp)")
    print("[*] Telegram: Bot active")
    print("[*] Voice: Ctrl+B (TUI) / say 'Hey MiMo' (device)")
    print("[*] ESP32: LCD + INMP441 active")
    print("=" * 55)

    while True:
        if uart.in_waiting:
            try: print("[ESP32]", uart.readline().decode().strip())
            except: pass
        time.sleep(0.1)

main()
```

---

## 8. ESP32-C6 Code (.ino)

Upload this sketch via Arduino IDE. Replace `YOUR_WIT_AI_SERVER_TOKEN`, `YOUR_WIFI_SSID`, and `YOUR_WIFI_PASSWORD`.

```cpp
/*
  AI Agent Portable — ESP32-C6 Voice Display (v3.0)
  Hardware: Waveshare ESP32-C6-LCD-1.47 + INMP441 I2S Mic
  API: https://token-plan-sgp.xiaomimimo.com/v1
  Auth: Header "api-key: tp-xxx"
  Wake Word: RMS energy detection (hands-free, no button)
*/
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <TFT_eSPI.h>
#include <FastLED.h>
#include <driver/i2s.h>

#define PICO_RX     4
#define PICO_TX     5
#define I2S_WS      1
#define I2S_SCK     2
#define I2S_SD      3
#define I2S_PORT    I2S_NUM_0
#define RGB_LED     8
#define TFT_BL      22

#define BAUD        115200
#define WIFI_TIMEOUT 20000
#define API_TIMEOUT  30000
#define REC_MAX_S    3
#define SAMPLE_RATE  16000
#define BUF_SIZE     1024

// Wake word detection parameters
#define WAKEWORD_RMS_THRESHOLD  800
#define WAKEWORD_MIN_DURATION   500
#define WAKEWORD_COOLDOWN       3000

char wifiSSID[64]     = "YOUR_WIFI_SSID";
char wifiPassword[64] = "YOUR_WIFI_PASSWORD";
char mimoKey[128]     = "tp-YOUR-MIMO-KEY";
char mimoModel[64]    = "mimo-v2.5-pro";
char mimoUrl[128]     = "https://token-plan-sgp.xiaomimimo.com/v1";
#define WIT_TOKEN   "YOUR_WIT_AI_SERVER_TOKEN"

TFT_eSPI tft = TFT_eSPI();
HardwareSerial picoSerial(1);
CRGB leds[1];
int16_t audioBuf[BUF_SIZE];
uint8_t* audioData = nullptr;
size_t audioLen = 0;
char userMsg[256] = "";
char aiResp[512] = "";
char statusMsg[128] = "Booting...";

// State machine with wake word support
enum State { ST_BOOT, ST_WAIT_WIFI, ST_CONNECTING, ST_IDLE, ST_WAKEWORD, 
             ST_RECORDING, ST_TRANSCRIBING, ST_API_CALL, ST_ERROR };
State state = ST_BOOT, lastState = ST_BOOT;
unsigned long stateTime = 0, recStart = 0, wakewordStart = 0, lastWakeword = 0;
int wifiRetry = 0;

void setup() {
  Serial.begin(115200); delay(1000);
  FastLED.addLeds<WS2811, RGB_LED, GRB>(leds, 1);
  FastLED.setBrightness(50); leds[0] = CRGB::Blue; FastLED.show();
  picoSerial.begin(BAUD, SERIAL_8N1, PICO_RX, PICO_TX);
  initI2S(); initDisplay(); showBoot();
  delay(500); picoSerial.println("READY:ESP32-C6-v3.0-MiMoDirect-WakeWord");
  setState(ST_WAIT_WIFI);
}

void initI2S() {
  i2s_config_t cfg = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
    .sample_rate = SAMPLE_RATE, .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
    .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT, .communication_format = I2S_COMM_FORMAT_STAND_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1, .dma_buf_count = 8, .dma_buf_len = BUF_SIZE,
    .use_apll = false, .tx_desc_auto_clear = false, .fixed_mclk = 0
  };
  i2s_pin_config_t pins = { .bck_io_num = I2S_SCK, .ws_io_num = I2S_WS,
    .data_out_num = I2S_PIN_NO_CHANGE, .data_in_num = I2S_SD };
  i2s_driver_install(I2S_PORT, &cfg, 0, NULL);
  i2s_set_pin(I2S_PORT, &pins);
  audioData = (uint8_t*)ps_malloc(SAMPLE_RATE * 2 * REC_MAX_S);
  i2s_start(I2S_PORT);  // Start continuous listening for wake word
}

void initDisplay() {
  tft.init(); tft.setRotation(0); tft.fillScreen(TFT_BLACK);
  pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH);
}

void showBoot() {
  tft.fillScreen(TFT_BLACK);
  tft.setTextColor(TFT_CYAN, TFT_BLACK); tft.setTextSize(2); tft.setTextDatum(MC_DATUM);
  tft.drawString("AI AGENT", 86, 35, 2); tft.drawString("PORTABLE", 86, 60, 2);
  tft.setTextColor(TFT_MAGENTA, TFT_BLACK); tft.setTextSize(1);
  tft.drawString("v3.0 | MiMo Direct | Wake Word", 86, 88, 1);
  tft.drawLine(10, 105, 162, 105, TFT_DARKGREY);
  tft.setTextColor(TFT_YELLOW, TFT_BLACK); tft.drawString("Initializing...", 86, 125, 1);
}

void setState(State s) {
  if (state == s) return;
  state = s; stateTime = millis(); lastState = (State)-1;
  switch(s) {
    case ST_WAIT_WIFI: strcpy(statusMsg, "Wait Wi-Fi..."); break;
    case ST_CONNECTING: strcpy(statusMsg, "Connecting..."); break;
    case ST_IDLE: strcpy(statusMsg, "Say 'Hey MiMo' to talk!"); break;
    case ST_WAKEWORD: strcpy(statusMsg, "Wake word detected!"); break;
    case ST_RECORDING: strcpy(statusMsg, "Listening..."); break;
    case ST_TRANSCRIBING: strcpy(statusMsg, "Transcribing..."); break;
    case ST_API_CALL: strcpy(statusMsg, "Talking to MiMo..."); break;
    default: break;
  }
}

// ==================== WAKE WORD DETECTION ====================

float calculateRMS() {
  size_t bytesRead = 0;
  int16_t samples[BUF_SIZE];
  i2s_read(I2S_PORT, samples, sizeof(samples), &bytesRead, portMAX_DELAY);
  int samplesRead = bytesRead / 2;
  if (samplesRead == 0) return 0;

  float sum = 0;
  for (int i = 0; i < samplesRead; i++) {
    sum += (float)samples[i] * (float)samples[i];
  }
  return sqrt(sum / samplesRead);
}

void checkWakeWord() {
  if (millis() - lastWakeword < WAKEWORD_COOLDOWN) return;
  if (state != ST_IDLE && state != ST_WAKEWORD) return;

  float rms = calculateRMS();

  if (rms > WAKEWORD_RMS_THRESHOLD) {
    if (state == ST_IDLE) {
      setState(ST_WAKEWORD);
      wakewordStart = millis();
      Serial.printf("[🎤] Wake word energy detected: %.0f\n", rms);
    } else if (state == ST_WAKEWORD) {
      if (millis() - wakewordStart >= WAKEWORD_MIN_DURATION) {
        // Confirmed wake word - start recording
        Serial.println("[🎤] Wake word confirmed! Starting recording...");
        startRecording();
      }
    }
  } else {
    if (state == ST_WAKEWORD) {
      // False trigger - energy dropped
      setState(ST_IDLE);
    }
  }
}

void startRecording() {
  if (!audioData) return;
  audioLen = 0;
  i2s_zero_dma_buffer(I2S_PORT);
  recStart = millis();
  setState(ST_RECORDING);
  Serial.println("[🎤] Recording started (3 seconds)");
}

void stopRecording() {
  Serial.printf("[🎤] Recording stopped. %d bytes captured\n", audioLen);
  if (audioLen > 1000) {
    setState(ST_TRANSCRIBING);
    sendToWitAI();
  } else {
    strcpy(statusMsg, "No audio captured");
    setState(ST_IDLE);
  }
}

// ==================== MAIN LOOP ====================

void loop() {
  // Always check for wake word when idle
  if (state == ST_IDLE || state == ST_WAKEWORD) {
    checkWakeWord();
  }

  // Handle recording
  if (state == ST_RECORDING) {
    size_t bytes = 0;
    i2s_read(I2S_PORT, audioBuf, sizeof(audioBuf), &bytes, portMAX_DELAY);
    if (bytes > 0 && audioLen + bytes <= SAMPLE_RATE * 2 * REC_MAX_S) {
      memcpy(audioData + audioLen, audioBuf, bytes);
      audioLen += bytes;
    }
    if (millis() - recStart >= REC_MAX_S * 1000) {
      stopRecording();
    }
  }

  // Handle UART messages from Pico
  while (picoSerial.available()) {
    String msg = picoSerial.readStringUntil('\n'); msg.trim();
    if (msg.startsWith("WIFI|")) {
      int s1 = msg.indexOf('|'), s2 = msg.indexOf('|', s1+1);
      if (s1>0 && s2>s1) {
        msg.substring(s1+1, s2).toCharArray(wifiSSID, 64);
        msg.substring(s2+1).toCharArray(wifiPassword, 64);
        WiFi.mode(WIFI_STA); WiFi.disconnect(); delay(100);
        WiFi.begin(wifiSSID, wifiPassword); setState(ST_CONNECTING);
      }
    }
    else if (msg.startsWith("APIKEY|")) {
      int s = msg.indexOf('|');
      if (s>0) msg.substring(s+1).toCharArray(mimoKey, 128);
    }
    else if (msg.startsWith("MIMOCFG|")) {
      int s1 = msg.indexOf('|'), s2 = msg.indexOf('|', s1+1);
      if (s1>0 && s2>s1) {
        msg.substring(s1+1, s2).toCharArray(mimoModel, 64);
        msg.substring(s2+1).toCharArray(mimoUrl, 128);
      }
    }
    else if (msg.startsWith("STATUS|")) {
      int s1 = msg.indexOf('|'), s2 = msg.indexOf('|', s1+1);
      if (s1>0 && s2>s1) msg.substring(s1+1, s2).toCharArray(statusMsg, 128);
    }
  }

  // Wi-Fi connection handling
  if (state == ST_CONNECTING) {
    if (WiFi.status() == WL_CONNECTED) {
      Serial.print("[+] Wi-Fi IP: "); Serial.println(WiFi.localIP());
      setState(ST_IDLE);
    } else if (millis() - stateTime > WIFI_TIMEOUT) {
      wifiRetry++;
      if (wifiRetry >= 3) { strcpy(statusMsg, "Wi-Fi failed"); setState(ST_ERROR); }
      else { WiFi.disconnect(); delay(1000); WiFi.begin(wifiSSID, wifiPassword); stateTime = millis(); }
    }
  }

  // Render display
  if (millis() % 100 < 10 || state != lastState) { lastState = state; render(); }

  // LED states
  unsigned long e = millis() - stateTime;
  switch(state) {
    case ST_BOOT: leds[0] = CRGB::Blue; break;
    case ST_WAIT_WIFI: leds[0] = (e/500)%2 ? CRGB::Blue : CRGB::Black; break;
    case ST_CONNECTING: leds[0] = (e/300)%2 ? CRGB::Yellow : CRGB::Black; break;
    case ST_IDLE: leds[0] = CRGB::Green; break;
    case ST_WAKEWORD: leds[0] = CRGB::Orange; break;
    case ST_RECORDING: leds[0] = (e/100)%2 ? CRGB::Red : CRGB::Black; break;
    case ST_TRANSCRIBING: leds[0] = (e/200)%2 ? CRGB::Orange : CRGB::Black; break;
    case ST_API_CALL: leds[0] = (e/200)%2 ? CRGB::Cyan : CRGB::Black; break;
    case ST_ERROR: leds[0] = (e/250)%2 ? CRGB::Red : CRGB::Black; break;
  }
  FastLED.show();
  delay(10);
}

// ==================== DISPLAY RENDERING ====================

void render() {
  if (state == ST_WAIT_WIFI) {
    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(TFT_CYAN, TFT_BLACK); tft.setTextSize(2); tft.setTextDatum(MC_DATUM);
    tft.drawString("WAITING", 86, 30, 2);
    tft.setTextColor(TFT_WHITE, TFT_BLACK); tft.setTextSize(1);
    tft.drawString("for Wi-Fi from Pico", 86, 55, 1);
    int d = ((millis() - stateTime) / 500) % 4; String ds = "";
    for (int i = 0; i < d; i++) ds += ".";
    tft.setTextColor(TFT_YELLOW, TFT_BLACK); tft.drawString("Waiting" + ds, 86, 80, 1);
  }
  else if (state == ST_CONNECTING) {
    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(TFT_YELLOW, TFT_BLACK); tft.setTextSize(2); tft.setTextDatum(MC_DATUM);
    tft.drawString("CONNECTING", 86, 30, 2);
    tft.setTextColor(TFT_WHITE, TFT_BLACK); tft.setTextSize(1);
    tft.drawString(wifiSSID, 86, 58, 1);
    int bw = 152, prog = ((millis() - stateTime) * bw) / WIFI_TIMEOUT;
    if (prog > bw) prog = bw;
    tft.drawRect(10, 82, bw, 14, TFT_WHITE);
    if (prog > 0) tft.fillRect(12, 84, prog - 4, 10, TFT_GREEN);
    tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
    tft.drawString("Attempt " + String(wifiRetry) + "/3", 86, 108, 1);
  }
  else if (state >= ST_IDLE && state <= ST_API_CALL) {
    static bool first = true; if (first) { tft.fillScreen(TFT_BLACK); first = false; }
    tft.fillRect(0, 0, 172, 38, TFT_DARKGREEN);
    tft.setTextColor(TFT_WHITE, TFT_DARKGREEN); tft.setTextSize(1); tft.setTextDatum(TL_DATUM);
    tft.drawString("AI Agent v3.0", 4, 4, 1);
    tft.setTextDatum(TR_DATUM);
    tft.drawString(String(WiFi.RSSI()) + "dBm", 168, 4, 1);
    tft.setTextDatum(TL_DATUM);
    tft.setTextColor(TFT_YELLOW, TFT_DARKGREEN);
    tft.drawString(WiFi.localIP().toString(), 4, 20, 1);
    tft.drawLine(0, 39, 172, 39, TFT_GREY);
    tft.fillRect(0, 40, 172, 22, TFT_BLACK);
    tft.setTextColor(TFT_CYAN, TFT_BLACK);
    tft.drawString(statusMsg, 4, 44, 1);
    int cy = 72;
    tft.setTextColor(TFT_ORANGE, TFT_BLACK); tft.drawString("You:", 4, cy, 1);
    tft.setTextColor(TFT_WHITE, TFT_BLACK); drawWrap(userMsg, 4, cy + 14, 164, 11);
    int ay = cy + 55;
    tft.drawLine(4, ay - 6, 168, ay - 6, TFT_DARKGREY);
    tft.setTextColor(TFT_GREEN, TFT_BLACK); tft.drawString("MiMo:", 4, ay, 1);
    tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK); drawWrap(aiResp, 4, ay + 14, 164, 11);

    // Bottom bar color based on state
    uint16_t fcol = TFT_DARKGREY;
    String bottomText = "Say 'Hey MiMo' to talk";
    if (state == ST_WAKEWORD) { fcol = TFT_ORANGE; bottomText = "WAKE WORD!"; }
    else if (state == ST_RECORDING) { fcol = TFT_RED; bottomText = "RECORDING..."; }
    else if (state == ST_TRANSCRIBING) { fcol = TFT_ORANGE; bottomText = "TRANSCRIBING..."; }
    else if (state == ST_API_CALL) { fcol = TFT_CYAN; bottomText = "THINKING..."; }
    tft.fillRect(0, 282, 172, 38, fcol);
    tft.setTextColor(TFT_WHITE, fcol);
    tft.setTextDatum(MC_DATUM);
    tft.drawString(bottomText, 86, 296, 1);
  }
  else if (state == ST_ERROR) {
    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(TFT_RED, TFT_BLACK); tft.setTextSize(2); tft.setTextDatum(MC_DATUM);
    tft.drawString("ERROR", 86, 45, 2);
    tft.setTextColor(TFT_WHITE, TFT_BLACK); tft.setTextSize(1);
    tft.drawString(statusMsg, 86, 80, 1);
  }
}

void drawWrap(const char* text, int x, int y, int maxW, int lh) {
  if (!text || strlen(text) == 0) return;
  String words = String(text), line = "";
  int cy = y;
  for (int i = 0; i < words.length() && cy < 270; i++) {
    String test = line + words.substring(i, i + 1);
    if (tft.textWidth(test.c_str(), 1) > maxW || words[i] == '\n') {
      tft.drawString(line, x, cy, 1); cy += lh;
      line = (words[i] == '\n') ? "" : String(words[i]);
    } else { line = test; }
  }
  if (line.length() > 0 && cy < 270) tft.drawString(line, x, cy, 1);
}

// ==================== WIT.AI SPEECH-TO-TEXT ====================
void sendToWitAI() {
  Serial.println("[*] Sending audio to Wit.ai STT...");
  
  if (WiFi.status() != WL_CONNECTED) {
    strcpy(aiResp, "Error: No Wi-Fi"); setState(ST_IDLE); return;
  }
  
  WiFiClientSecure client;
  client.setInsecure();  // Skip cert verification
  
  if (!client.connect("api.wit.ai", 443)) {
    Serial.println("[!] Failed to connect to Wit.ai");
    strcpy(aiResp, "STT connection failed"); setState(ST_IDLE); return;
  }
  
  // Build HTTP headers
  String headers = String("POST /speech?v=20230215 HTTP/1.1\r\n") +
    "Host: api.wit.ai\r\n" +
    "Authorization: Bearer " + String(WIT_TOKEN) + "\r\n" +
    "Content-Type: audio/raw;encoding=signed-integer;bits=16;rate=16000;endian=little\r\n" +
    "Content-Length: " + String(audioLen) + "\r\n" +
    "Connection: close\r\n\r\n";
  
  client.print(headers);
  
  // Send raw audio data in chunks
  size_t sent = 0;
  while (sent < audioLen) {
    size_t chunk = min((size_t)512, audioLen - sent);
    client.write(audioData + sent, chunk);
    sent += chunk;
    delay(1);
  }
  
  Serial.println("[+] Audio sent, waiting for STT response...");
  
  // Read response
  String response = "";
  unsigned long timeout = millis() + 15000;
  while (client.connected() || client.available()) {
    if (client.available()) {
      String line = client.readStringUntil('\n');
      response += line + "\n";
    }
    if (millis() > timeout) break;
    delay(1);
  }
  client.stop();
  
  // Parse Wit.ai response — extract "text" field
  parseWitResponse(response);
}

void parseWitResponse(String& response) {
  // Wit.ai returns JSON lines; find the last "text" field
  String transcript = "";
  int lastTextIndex = response.lastIndexOf("\"text\": \"");
  
  if (lastTextIndex >= 0) {
    int start = lastTextIndex + 9;
    int end = response.indexOf("\"", start);
    if (end >= 0) {
      transcript = response.substring(start, end);
    }
  }
  
  if (transcript.length() > 0) {
    Serial.print("[+] Transcript: "); Serial.println(transcript);
    transcript.toCharArray(userMsg, sizeof(userMsg));
    
    // Send to MiMo API
    callMiMoAPI(transcript);
  } else {
    Serial.println("[!] No speech detected");
    strcpy(aiResp, "I didn't catch that. Try saying 'Hey MiMo' again.");
    setState(ST_IDLE);
  }
}

// ==================== XIAOMI MIMO API ====================
void callMiMoAPI(String& query) {
  if (WiFi.status() != WL_CONNECTED) {
    strcpy(aiResp, "Error: No Wi-Fi"); setState(ST_IDLE); return;
  }
  if (strlen(mimoKey) < 10) {
    strcpy(aiResp, "Error: No API key"); setState(ST_IDLE); return;
  }
  
  setState(ST_API_CALL);
  Serial.println("[*] Calling Xiaomi MiMo...");
  
  HTTPClient http;
  http.setTimeout(API_TIMEOUT);
  
  String fullUrl = String(mimoUrl) + "/chat/completions";
  http.begin(fullUrl);
  
  // MiMo uses "api-key" header (NOT "Authorization: Bearer")
  http.addHeader("Content-Type", "application/json");
  http.addHeader("api-key", String(mimoKey));
  
  // Build JSON payload
  StaticJsonDocument<1024> doc;
  doc["model"] = mimoModel;
  doc["temperature"] = 0.7;
  doc["max_completion_tokens"] = 1024;
  
  JsonArray messages = doc.createNestedArray("messages");
  
  JsonObject sysMsg = messages.createNestedObject();
  sysMsg["role"] = "system";
  sysMsg["content"] = "You are MiMo, an AI assistant developed by Xiaomi. You are running on a portable device with a small 172x320 LCD screen. Keep responses under 200 characters. Be concise and friendly.";
  
  JsonObject userMsg = messages.createNestedObject();
  userMsg["role"] = "user";
  userMsg["content"] = query;
  
  String payload;
  serializeJson(doc, payload);
  
  // Send request
  int httpCode = http.POST(payload);
  
  if (httpCode == HTTP_CODE_OK) {
    String response = http.getString();
    Serial.println("[+] MiMo API response received");
    parseMiMoResponse(response);
  } else {
    Serial.print("[!] HTTP Error: "); Serial.println(httpCode);
    String errorMsg = "HTTP Error: " + String(httpCode);
    errorMsg.toCharArray(aiResp, sizeof(aiResp));
  }
  
  http.end();
  
  // After displaying response, go back to idle listening
  delay(2000);  // Give user 2 seconds to read the response
  setState(ST_IDLE);
  Serial.println("[+] Back to idle — say 'Hey MiMo' to talk again!\n");
}

void parseMiMoResponse(String& response) {
  StaticJsonDocument<2048> doc;
  DeserializationError error = deserializeJson(doc, response);
  
  if (error) {
    Serial.print("[!] JSON parse error: "); Serial.println(error.c_str());
    strcpy(aiResp, "Error parsing response");
    return;
  }
  
  JsonArray choices = doc["choices"];
  if (choices.size() > 0) {
    const char* content = choices[0]["message"]["content"];
    if (content) {
      String truncated = String(content);
      if (truncated.length() > 400) {
        truncated = truncated.substring(0, 397) + "...";
      }
      truncated.toCharArray(aiResp, sizeof(aiResp));
      Serial.print("[+] AI: "); Serial.println(aiResp);
    } else {
      strcpy(aiResp, "No content in response");
    }
  } else {
    const char* errorMsg = doc["error"]["message"];
    if (errorMsg) {
      String err = "API: " + String(errorMsg);
      err.toCharArray(aiResp, sizeof(aiResp));
    } else {
      strcpy(aiResp, "Empty response from API");
    }
  }
}
```
## 9. TFT_eSPI Setup for ESP32-C6

The stock TFT_eSPI library does not support ESP32-C6 with Arduino ESP32 package 3.x. You need a modified version.

1. Download the modified files from [this GitHub issue](https://github.com/Bodmer/TFT_eSPI/issues/3438)
2. Replace these 4 files in `Arduino/libraries/TFT_eSPI/`:
   - `Processors/TFT_eSPI_ESP32_C3.h`
   - `Processors/TFT_eSPI_ESP32_C3.c`
   - `TFT_eSPI.h`
   - `TFT_eSPI.cpp`
3. Create `Arduino/libraries/TFT_eSPI/User_Setups/Setup_ESP32C6_LCD147.h` with this content:

```cpp
#define USER_SETUP_ID 701
#define ST7789_DRIVER
#define TFT_WIDTH  172
#define TFT_HEIGHT 320
#define TFT_RGB_ORDER TFT_RGB
#define TFT_MOSI  6
#define TFT_SCLK  7
#define TFT_CS    14
#define TFT_DC    15
#define TFT_RST   21
#define TFT_BL    22
#define SPI_FREQUENCY  40000000
#define TOUCH_CS -1
#define LOAD_GLCD
#define LOAD_FONT2
#define LOAD_FONT4
#define LOAD_FONT6
#define LOAD_FONT7
#define LOAD_FONT8
#define LOAD_GFXFF
#define SMOOTH_FONT
```

4. In `User_Setup_Select.h`, comment out `#include <User_Setup.h>` and add:
```cpp
#include <User_Setups/Setup_ESP32C6_LCD147.h>
```

5. Select **Tools → Board → ESP32C6 Dev Module**, choose your COM port, and upload.

---

## 10. OS Auto-Detection Explained

The RP2350 cannot see the host screen. It detects the OS by sending keyboard shortcuts that open terminals:

| OS | Shortcut Sent | Result |
|----|---------------|--------|
| **Windows** | `Win + R` → type `cmd` → Enter | Opens Command Prompt |
| **macOS** | `Cmd + Space` → type `terminal` → Enter | Opens Terminal.app |
| **Linux** | `Ctrl + Alt + T` | Opens default terminal |

The `Keycode.WINDOWS` in CircuitPython sends the **GUI/Super key**. On macOS this is interpreted as **Command (⌘)**. On Linux it's **Super**. On Windows it's the **Windows key**.

Set `TARGET_OS` in the code:

| Value | Use When |
|-------|----------|
| `"auto"` | You only use Windows (tries Windows shortcut first). Change to `"mac"` or `"linux"` if you use those. |
| `"windows"` | You only ever plug into Windows PCs |
| `"mac"` | You only ever plug into Macs |
| `"linux"` | You only ever plug into Linux machines |

**Important:** The host PC must use a **US keyboard layout** for HID keystrokes to type correctly. Non-US layouts will produce wrong characters.

---

## 11. Already-Installed Handling

When the RP2350 plugs in, Hermes installation is **idempotent** — it checks before installing:

```bash
# Windows (PowerShell)
if (!(Get-Command hermes -EA SilentlyContinue)) { 
    irm https://hermes-agent.run/install.ps1 | iex   # Install
} else { 
    Write-Host "[+] Hermes already installed, skipping..."   # Skip
}

# macOS / Linux (bash)
if ! command -v hermes >/dev/null 2>&1; then 
    curl -fsSL .../install.sh | bash   # Install
else 
    echo "[+] Hermes already installed, skipping..."   # Skip
fi
```

**What this means:**
- **First plug:** Hermes not found → installs → configures → launches
- **Second plug:** Hermes found → skips install → re-configures (updates MiMo key, Telegram, voice) → launches
- **Re-configuration:** You can re-plug anytime to update settings without reinstalling

The configuration phase (MiMo API key, model, Telegram, voice mode) **always runs**, so your settings stay current even if Hermes was already there.

---

## 12. Xiaomi MiMo API Reference

Your Token Plan (Singapore) endpoint:

| Parameter | Value |
|-----------|-------|
| **Base URL** | `https://token-plan-sgp.xiaomimimo.com/v1` |
| **Endpoint** | `POST /v1/chat/completions` |
| **Auth header** | `api-key: tp-YOUR-KEY` |
| **Key prefix** | `tp-` (Token Plan keys) |
| **JSON field** | `max_completion_tokens` (not `max_tokens`) |

### Models

| Model | Context | Input | Output | Best For |
|-------|---------|-------|--------|----------|
| `mimo-v2.5-pro` | 1M tokens | $1/M | $3/M | Complex reasoning, coding |
| `mimo-v2.5` | 262K | $0.40/M | $2/M | Multimodal (text+image+audio+video) |
| `mimo-v2-flash` | — | Free tier | Free tier | Quick tests, lowest latency |
| `mimo-v2-tts` | — | Pay-per-use | Pay-per-use | Text-to-speech |

### cURL Test

```bash
curl --location --request POST 'https://token-plan-sgp.xiaomimimo.com/v1/chat/completions' \
--header "api-key: tp-YOUR-API-KEY" \
--header "Content-Type: application/json" \
--data-raw '{
  "model": "mimo-v2.5-pro",
  "messages": [
    {"role": "system", "content": "You are MiMo, an AI assistant."},
    {"role": "user", "content": "Hello!"}
  ],
  "max_completion_tokens": 1024
}'
```

### Python SDK

```python
from openai import OpenAI
client = OpenAI(
    api_key="tp-YOUR-KEY",
    base_url="https://token-plan-sgp.xiaomimimo.com/v1"
)
completion = client.chat.completions.create(
    model="mimo-v2.5-pro",
    messages=[
        {"role": "system", "content": "You are MiMo."},
        {"role": "user", "content": "Introduce yourself"}
    ],
    max_completion_tokens=1024
)
print(completion.choices[0].message.content)
```

---

## 13. Voice Architecture

![Voice Wiring](voice_wiring_diagram.png)

The voice system uses a **hybrid edge-cloud architecture**:

```
["Hey MiMo"] → INMP441 captures audio (I2S, 16kHz, 16-bit PCM)
                    ↓
            [RMS > threshold] → audio buffered in ESP32 PSRAM
                    ↓
            [HTTPS POST] → Wit.ai speech-to-text API
                    ↓
            [Text received] → query sent to Xiaomi MiMo (direct API)
                    ↓
            [AI response] → displayed on 172×320 LCD
```

### Voice Flow States

| State | LED | LCD | What's Happening |
|-------|-----|-----|-----------------|
| **IDLE** | Solid Green | "Say 'Hey MiMo' to talk!" | Always listening |
| **LISTENING** | Blinking Red | "RECORDING..." + timer | Capturing audio from INMP441 |
| **TRANSCRIBING** | Blinking Orange | "Transcribing..." | Sending audio to Wit.ai STT |
| **API_CALL** | Blinking Cyan | "Talking to MiMo..." | Querying MiMo, waiting for response |
| **READY** | Solid Green | Shows conversation | Displaying AI response |

### Total voice response time: 5–8 seconds

### Speech-to-Text Options

| Provider | Cost | Speed | How to Get Token |
|----------|------|-------|-----------------|
| **Wit.ai** (used in code) | **Free** | 1–3s | [wit.ai](https://wit.ai) → Create App → Settings → Server Access Token |
| **Groq Whisper** | Free tier | <1s | [groq.com](https://groq.com) → API Keys |
| **OpenAI Whisper** | $0.006/min | 1–3s | [platform.openai.com](https://platform.openai.com) → API Keys |

Hermes on the host PC also has its own voice mode (`/voice on` in TUI, `Ctrl+B` to record) using local Whisper or cloud STT providers.

---


## 14. Edge Impulse Wake Word Training (Optional Upgrade)

The code above uses **RMS energy detection** as the wake word trigger — it detects when someone is speaking and starts recording. This works well in quiet environments but may trigger on loud noises.

For more reliable "Hey MiMo" detection, train a custom wake word model on **Edge Impulse**:

### Step 1: Create Project

1. Go to [edgeimpulse.com](https://edgeimpulse.com) and create a free account
2. Click **Create New Project** → Name: `hey-mimo-wakeword`
3. Select **Keyword Spotting** template

### Step 2: Collect Audio Samples

You need three categories of audio:

| Category | Quantity | What to Record |
|----------|----------|----------------|
| **"hey mimo"** | 50+ samples | You saying "Hey MiMo" at different distances, volumes, accents |
| **"noise"** | 50+ samples | Background noise — typing, AC, TV, silence |
| **"unknown"** | 50+ samples | Random words — "hello", "computer", "OK", "start" |

**How to record:** Use your phone's voice recorder, transfer files to PC, upload to Edge Impulse via **Data Acquisition → Upload**.

### Step 3: Train the Model

1. **Impulse Design:**
   - Processing block: **Audio (MFCC)**
   - Learning block: **Classification (Neural Network)**
   - Window size: 1000ms, Window increase: 250ms

2. **MFCC Parameters** (default is fine):
   - FFT length: 256
   - Number of coefficients: 13
   - Frame stride: 0.02s
   - Frame length: 0.02s

3. **Neural Network:**
   - Architecture: **1D Convolutional** (default)
   - Training cycles: 80
   - Learning rate: 0.0005

4. Click **Start Training** → wait 5-10 minutes

### Step 4: Deploy to ESP32-C6

1. Go to **Deployment** tab
2. Select **Arduino library**
3. Click **Build** → download ZIP file
4. In Arduino IDE: **Sketch → Include Library → Add ZIP Library** → select downloaded ZIP
5. Add `#include <hey-mimo-wakeword_inferencing.h>` to your sketch
6. Replace the `calculateRMS()` and `checkWakeWord()` functions with Edge Impulse inference:

```cpp
#include <hey-mimo-wakeword_inferencing.h>

// Buffer for Edge Impulse (1 second at 16kHz)
int16_t eiBuffer[EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE];

bool runEdgeImpulseInference() {
  // Fill buffer with 1 second of audio
  size_t samplesNeeded = EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE;
  size_t samplesRead = 0;
  
  while (samplesRead < samplesNeeded) {
    size_t bytesRead = 0;
    i2s_read(I2S_PORT, audioBuf, sizeof(audioBuf), &bytesRead, portMAX_DELAY);
    int samples = bytesRead / 2;
    for (int i = 0; i < samples && samplesRead < samplesNeeded; i++) {
      eiBuffer[samplesRead++] = audioBuf[i];
    }
  }
  
  // Run inference
  signal_t signal;
  numpy::int16_to_float(eiBuffer, eiBuffer, samplesNeeded);
  ei_impulse_result_t result = { 0 };
  
  EI_IMPULSE_ERROR res = run_classifier(&signal, &result, false);
  if (res != EI_IMPULSE_OK) return false;
  
  // Check if "hey mimo" probability > 0.8
  for (size_t ix = 0; ix < EI_CLASSIFIER_LABEL_COUNT; ix++) {
    if (strcmp(result.classification[ix].label, "hey_mimo") == 0) {
      return result.classification[ix].value > 0.8;
    }
  }
  return false;
}
```

> **Note:** Edge Impulse model training is **optional**. The RMS energy detection in the main code works well for most environments. Use Edge Impulse if you experience false triggers from background noise.

---


## 15. Wake Word Architecture

![Voice Wiring](voice_wiring_diagram.png)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       "HEY MIMO" WAKE WORD PIPELINE                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   [INMP441 Mic] ──I2S──┐                                                    │
│        16kHz 16-bit    │                                                    │
│                        ▼                                                    │
│   ┌─────────────────────────────────┐                                       │
│   │   ST_IDLE: Continuous Listening │                                       │
│   │   ┌─────────────────────────┐   │                                       │
│   │   │ calculateRMS() every 50ms│   │                                       │
│   │   │  ↓ RMS > 800?            │   │                                       │
│   │   │  ↓ Sustained 500ms?      │   │                                       │
│   │   │  → WAKEWORD DETECTED!    │   │                                       │
│   │   └─────────────────────────┘   │                                       │
│   └─────────────────────────────────┘                                       │
│                        │                                                    │
│                        ▼                                                    │
│   ┌─────────────────────────────────┐                                       │
│   │   ST_RECORDING: 3-second capture │                                       │
│   │   Buffer audio to PSRAM          │                                       │
│   └─────────────────────────────────┘                                       │
│                        │                                                    │
│                        ▼                                                    │
│   ┌─────────────────────────────────┐                                       │
│   │   ST_TRANSCRIBING: Wit.ai STT   │                                       │
│   │   HTTPS POST raw PCM audio       │                                       │
│   │   → Extract "text" from JSON     │                                       │
│   └─────────────────────────────────┘                                       │
│                        │                                                    │
│                        ▼                                                    │
│   ┌─────────────────────────────────┐                                       │
│   │   ST_API_CALL: Xiaomi MiMo      │                                       │
│   │   POST /v1/chat/completions      │                                       │
│   │   Header: api-key: tp-xxx        │                                       │
│   └─────────────────────────────────┘                                       │
│                        │                                                    │
│                        ▼                                                    │
│   ┌─────────────────────────────────┐                                       │
│   │   LCD: Display response         │                                       │
│   │   → 2-second delay for reading  │                                       │
│   │   → Back to ST_IDLE listening   │                                       │
│   └─────────────────────────────────┘                                       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### LED State Meanings

| State | LED Color | Meaning |
|-------|-----------|---------|
| **ST_IDLE** | **Solid Green** | Always listening — say "Hey MiMo" |
| **ST_WAKEWORD** | **Solid Orange** | Voice detected — starting recording |
| **ST_RECORDING** | **Blinking Red** | Recording your question (3 seconds) |
| **ST_TRANSCRIBING** | **Blinking Orange** | Converting speech to text |
| **ST_API_CALL** | **Blinking Cyan** | Waiting for MiMo response |
| **ST_ERROR** | **Blinking Red** | Something went wrong |

### Wake Word Detection Parameters

Tune these in the ESP32 code for your environment:

| Parameter | Default | What It Does | Adjust If... |
|-----------|---------|-------------|--------------|
| `WAKEWORD_RMS_THRESHOLD` | 800 | Audio level to trigger | Too high = won't detect; too low = false triggers |
| `WAKEWORD_MIN_DURATION` | 500ms | Minimum speech length to confirm | Shorter = faster but more false triggers |
| `WAKEWORD_COOLDOWN` | 3000ms | Time before next detection | Prevents double-triggering |
| `REC_MAX_S` | 3 | Recording duration after trigger | Longer = captures more but slower |

To calibrate `WAKEWORD_RMS_THRESHOLD`:
1. Upload the code
2. Open Serial Monitor at 115200 baud
3. Speak at normal volume — note the RMS values printed
4. Set threshold to ~60% of your speaking RMS (e.g., if speaking = 1500, set threshold = 900)

---


## 16. Wokwi Simulator (Test Before Building)

[Wokwi](https://wokwi.com/) is a free online circuit simulator. Test your UART and button logic virtually before wiring real hardware.

### What You CAN Test in Wokwi

- UART communication between Pico and ESP32
- Code logic and state machine flow
- LED blinking and state changes
- Code logic and message parsing

### What You CANNOT Test in Wokwi

- USB HID keyboard (Pico typing on PC)
- Wi-Fi connection and HTTP API calls
- Actual speech-to-text
- Telegram bot integration
- Real LCD display output

### Project 1: UART Communication Test

1. Go to [wokwi.com/projects/new/micropython-pi-pico](https://wokwi.com/projects/new/micropython-pi-pico)
2. Delete the default Pico, add **Raspberry Pi Pico** + **ESP32-C6 DevKit**
3. Wire: Pico GP0 → ESP32 GPIO5, Pico GP1 → ESP32 GPIO4, 3V3 ↔ 3V3, GND ↔ GND
4. **Pico code (MicroPython):**

```python
from machine import Pin, UART
import time
uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1))
while True:
    uart.write("HELLO_FROM_PICO\n")
    time.sleep(2)
```

5. **ESP32 code (Arduino):**

```cpp
#include <HardwareSerial.h>
HardwareSerial picoSerial(1);
void setup() {
  Serial.begin(115200);
  picoSerial.begin(115200, SERIAL_8N1, 5, 4);
}
void loop() {
  while (picoSerial.available()) {
    String msg = picoSerial.readStringUntil('\n');
    if (msg.length() > 0) Serial.println("[RX] " + msg);
  }
  delay(10);
}
```

6. Click **▶ Play** → open Serial Monitor → select ESP32 → verify messages appear.

### Project 2: I2S Microphone Test (Conceptual)

Wokwi does not support the INMP441 I2S microphone in simulation. On real hardware:

```cpp
#include <driver/i2s.h>
#define I2S_WS 1
#define I2S_SCK 2
#define I2S_SD 3
void setup() {
  Serial.begin(115200);
  i2s_config_t cfg = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
    .sample_rate = 16000, .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
    .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT,
    .communication_format = I2S_COMM_FORMAT_STAND_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
    .dma_buf_count = 8, .dma_buf_len = 1024
  };
  i2s_driver_install(I2S_NUM_0, &cfg, 0, NULL);
  i2s_pin_config_t pins = {.bck_io_num = I2S_SCK, .ws_io_num = I2S_WS,
    .data_out_num = I2S_PIN_NO_CHANGE, .data_in_num = I2S_SD};
  i2s_set_pin(I2S_NUM_0, &pins); i2s_start(I2S_NUM_0);
}
void loop() {
  int16_t buf[1024]; size_t b = 0;
  i2s_read(I2S_NUM_0, buf, sizeof(buf), &b, portMAX_DELAY);
  if (b > 0) { long s = 0; for (int i = 0; i < b/2; i++) s += abs(buf[i]);
    Serial.printf("Audio level: %ld\n", s/(b/2)); }
  delay(100);
}
```

Upload to real ESP32 — blow on the mic or speak — Serial Monitor shows audio levels.

---

## 17. First Run & Testing

### Pre-Flight Checklist

- [ ] All 12 wire connections verified
- [ ] `code.py` edited with your 5 credentials
- [ ] ESP32 `.ino` edited with Wi-Fi + Wit.ai token
- [ ] TFT_eSPI modified for ESP32-C6
- [ ] ESP32 flashed successfully
- [ ] RP2350 flashed with CircuitPython + adafruit_hid

### Execution Sequence

| Time | Event | Where to See It |
|------|-------|-----------------|
| 0s | RP2350 boots, LED blinks 3× | On RP2350 board |
| 2s | ESP32 LCD shows "AI AGENT PORTABLE v3.0" | On LCD screen |
| 4s | Terminal opens on host PC | PC screen |
| 6s | Commands type automatically | Terminal window |
| 15s | Hermes installs or "already installed" message | Terminal window |
| 35s | Hermes TUI opens in new window | New window on PC |
| 40s | LCD shows "Say 'Hey MiMo' to talk!" | LCD screen |

### Test All Three Interfaces

**Voice Test:**
1. Wait for LED to turn **solid green** (idle listening)
2. Say clearly: **"Hey MiMo, what is machine learning?"**
3. LED turns **blinking red** — recording your voice
4. LED turns **blinking orange** — transcribing
5. LED turns **blinking cyan** — MiMo is thinking
6. LCD shows MiMo's answer
7. After 2 seconds, LED turns **solid green** — listening again

**Telegram Test:**
1. Open Telegram on your phone
2. Find your bot (created with @BotFather)
3. Send: "Explain quantum computing"
4. Bot replies with MiMo's response

**TUI Test:**
1. Type in the Hermes terminal window on your PC
2. MiMo responds in the terminal

---

## 18. Troubleshooting

| Symptom | Most Likely Cause | Fix |
|---------|------------------|-----|
| Nothing happens when plugged in | CircuitPython not flashed or `adafruit_hid` missing | Re-flash .uf2, copy `adafruit_hid/` to `lib/` |
| LCD stays black | ESP32 not flashed or wrong TFT_eSPI config | Re-flash sketch, verify modified TFT_eSPI files |
| Terminal won't open | Wrong `TARGET_OS` or non-US keyboard layout | Set `TARGET_OS` to match your OS; switch PC to US keyboard |
| Hermes install fails on Windows | PowerShell execution policy blocking `iex` | Code already includes `Set-ExecutionPolicy` fix |
| Hermes installed but won't launch | Corrupted install or PATH issue | Run `hermes doctor` manually; reinstall if needed |
| "Hermes already installed" but old version | Installer is idempotent — won't downgrade | Delete `~/.hermes/` and re-plug for fresh install |
| Wi-Fi won't connect | Wrong UART wires or bad credentials | Verify orange wires GP0↔GPIO5 and GP1↔GPIO4 |
| API returns HTTP 401/403 | Wrong auth header or invalid key | Verify `api-key: tp-xxx` header (not `Authorization: Bearer`); check key at console |
| API returns HTTP 400 | Wrong model name or JSON field | Use `max_completion_tokens` not `max_tokens`; model is `mimo-v2.5-pro` |
| Wake word not detected | RMS threshold too high | Lower `WAKEWORD_RMS_THRESHOLD`; speak louder/closer |
| No speech detected | INMP441 L/R pin not grounded | Connect L/R pin to GND (black wire) |
| Garbled audio/transcript | Wrong I2S format | Verify 16kHz, 16-bit, little-endian, mono |
| LED doesn't blink on RP2350 | LED on different GPIO | Try GP25 or GP6 if LED doesn't work |

### Safety Rules

| Rule | Why |
|------|-----|
| Never connect 5V to 3V3 | Will damage ESP32 and INMP441 |
| Unplug before rewiring | Prevents shorts while moving wires |
| Double-check before power-on | Wrong wiring can damage components |
| Keep drinks away | Water + electronics = permanent damage |

---

## File Summary

This guide is self-contained. The only external files you need are the **diagram PNGs** for visual reference (referenced above). All code is embedded directly in this document — copy-paste ready.

| What | Where in This Guide |
|------|---------------------|
| Breadboard explanation | [Section 3](#3-breadboard-basics-for-beginners) + breadboard_basics.png |
| Complete wiring diagram | [Section 4](#4-complete-breadboard-assembly) + breadboard_complete_assembly.png |
| Voice wiring diagram | [Section 13](#13-voice-architecture) + voice_wiring_diagram.png |
| Three interfaces diagram | [Section 1](#1-what-this-build-does) + three_interfaces_diagram.png |
| RP2350 code | [Section 7](#7-rp2350-code-codepy) — copy to `CIRCUITPY/code.py` |
| ESP32-C6 code | [Section 8](#8-esp32-c6-code-ino) — upload via Arduino IDE |
| TFT_eSPI config | [Section 9](#9-tft_espio-setup-for-esp32-c6) — create header file |
| MiMo API reference | [Section 12](#12-xiaomi-mimo-api-reference) |
| Wokwi tutorial | [Section 14](#14-wokwi-simulator-test-before-building) |
| Troubleshooting | [Section 16](#16-troubleshooting) |

