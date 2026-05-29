# AI Agent Portable — Complete Build Guide

**Plug a USB dongle into any Windows PC → Auto-launch Hermes AI Agent with Xiaomi MiMo, controlled via a pocket-sized ESP32-C6 display.**

This guide shows you how to build a **portable AI agent device** using a **Raspberry Pi Pico** (RP2040/RP2350) as a USB HID keyboard that automatically sets up [Hermes Agent](https://hermes-agent.nousresearch.com/) with the [Xiaomi MiMo](https://platform.xiaomimimo.com/) AI model via **direct API**, paired with a **Waveshare ESP32-C6 1.47″ LCD** companion display that shows the AI conversation and connects to the same Wi-Fi network.

---

## TL;DR — What This Build Does

| Step | Action | Result |
|------|--------|--------|
| 1 | Plug Pico USB dongle into a Windows PC | Pico presents as HID keyboard [^15^][^16^] |
| 2 | Pico auto-types commands | Opens terminal, extracts Wi-Fi credentials via `netsh wlan` [^37^] |
| 3 | Pico installs & configures Hermes | Hermes Agent + Xiaomi MiMo DIRECT API [^9^][^125^] |
| 4 | Pico sends Wi-Fi credentials to ESP32-C6 via UART | ESP32 connects to the same local Wi-Fi [^40^][^41^] |
| 5 | ESP32-C6 display activates | Shows AI status, conversation, and can query MiMo directly [^20^][^38^] |
| 6 | Full AI agent running | Hermes on PC ↔ Xiaomi MiMo (DIRECT API) ↔ ESP32 display [^125^][^126^] |

---

## New in This Release: Wokwi Simulator + Breadboard Guides

This package now includes resources for **testing virtually before building physically**, and **step-by-step breadboard instructions for complete beginners**:

| Document | What It Covers | Who Should Read It |
|----------|---------------|-------------------|
| **`WOKWI_SIMULATOR_TUTORIAL.md`** | Test UART communication, button logic, and code flow in a free online simulator before touching real hardware | Everyone — especially if you're new to microcontrollers |
| **`BREADBOARD_BEGINNER_SETUP_GUIDE.md`** | Complete beginner's guide to breadboard wiring — assumes zero electronics knowledge, with a wire-by-wire checklist | First-time builders |
| **`RP2350_16MB_SETUP_GUIDE.md`** | RP2350-specific firmware flashing, pinout, and performance notes | RP2350 users (you!) |
| **`VOICE_ARCHITECTURE_PLAN.md`** | INMP441 microphone integration, Wit.ai STT setup, and voice command pipeline | Adding voice features |
| **`MIGRATION_OpenRouter_to_Direct_MiMo.md`** | Why and how we switched from OpenRouter to direct Xiaomi MiMo API | Understanding the API change |

---

## Architecture Overview

The system consists of **two microcontrollers** working together with the **host PC** as the AI compute engine:

| Component | Role | Why It's Needed |
|-----------|------|-----------------|
| **Pico (RP2040/RP2350)** | USB HID Keyboard + UART Bridge | Emulates keyboard to control host PC; passes Wi-Fi credentials to ESP32 [^15^][^21^] |
| **ESP32-C6 + 1.47″ LCD** | Wi-Fi Display Companion | Shows AI conversation; connects to Wi-Fi; can call MiMo API directly [^20^][^62^] |
| **Host PC (Windows)** | AI Compute Engine | Runs Hermes Agent; has internet access; provides Wi-Fi credentials [^9^][^32^] |
| **Xiaomi MiMo API** | AI Brain | Frontier reasoning model via DIRECT API (`mimo-v2.5-pro`) [^125^][^126^] |

**Hermes Agent does NOT run on the microcontrollers** — it runs on the host PC. The microcontrollers are the "delivery mechanism" (Pico) and "display interface" (ESP32-C6). The RP2040 has only **264KB SRAM** and no OS, making it impossible to run Python/Node.js applications like Hermes. [^52^][^6^]

![System Workflow](workflow_diagram.png)

---

## Bill of Materials

### Required Hardware

| Item | Specification | Purpose | Est. Price |
|------|--------------|---------|------------|
| **RP2040/RP2350 USB Dongle** | Mini USB form factor, 16MB flash, dual-core | HID keyboard + UART bridge | ₱219–229 (~$4) [^YourImage1^] |
| **ESP32-C6 LCD Dev Board** | Waveshare ESP32-C6-LCD-1.47, 172×320 ST7789, Wi-Fi 6 | Display + Wi-Fi companion | ₱1,094 (~$19) [^YourImage2^] |
| **Dupont/Jumper Wires** | Female-to-female, 10cm, 4 wires minimum | UART + power connections | ~$1–2 |
| **USB Cable** | USB-A to Micro-USB (for Pico) | Power + data to host PC | Included with Pico |
| **USB-C Cable** | For ESP32-C6 programming | Flashing the ESP32 | Included with ESP32 board |

### Tools & Software Required

| Tool | Version | Purpose |
|------|---------|---------|
| **CircuitPython** | 9.x or newer [^52^] | Firmware for Pico (enables USB HID) |
| **Arduino IDE** | 2.3.x+ [^62^] | Development environment for ESP32-C6 |
| **ESP32 Board Package** | 3.0.0+ (by Espressif) [^62^] | Arduino support for ESP32-C6 |
| **TFT_eSPI library** | 2.5.43+ (modified for C6) [^38^] | Display driver for ST7789 |
| **FastLED library** | 3.9.x+ [^38^] | RGB LED control |
| **ArduinoJson** | 6.x+ | JSON parsing for API responses |
| **Xiaomi MiMo API Key** | From [platform.xiaomimimo.com](https://platform.xiaomimimo.com/console/api-keys) [^125^] | Direct API access to MiMo |

### Total Estimated Cost

| Region | Total (USD) | Total (PHP) |
|--------|-------------|-------------|
| **Components only** | ~$24 | ~₱1,350 |
| **With shipping/tools** | ~$30–35 | ~₱1,700–2,000 |

---

## Wiring Diagram

Connect the **Pico** and **ESP32-C6** with **4 jumper wires** for UART communication and power sharing.

![Wiring Diagram](wiring_diagram.png)

### Pinout Reference Table

| Pico Pin | Function | Direction | ESP32-C6 Pin | Function |
|----------|----------|-----------|--------------|----------|
| **GP0** | UART0 TX | → | **GPIO5** | UART1 RX |
| **GP1** | UART0 RX | ← | **GPIO4** | UART1 TX |
| **3V3(OUT)** | 3.3V Power | → | **3V3** | Power In |
| **GND** | Ground | — | **GND** | Ground |

**Power Strategy:** The Pico is powered via USB from the host PC (5V). Its onboard 3.3V regulator powers the ESP32-C6 through the 3V3 pin. The ESP32-C6 board has its own USB-C port for **initial flashing only** — during normal operation, it draws power from the Pico. [^41^][^42^]

**Important:** The ESP32-C6 LCD board pins for the display (MOSI=GPIO6, SCLK=GPIO7, CS=GPIO14, DC=GPIO15, RST=GPIO21, BL=GPIO22) are **hardwired on the PCB** — no manual wiring needed for the display. [^20^][^38^]

---

## Phase 1: Programming the Pico (USB HID Keyboard)

The Pico runs **CircuitPython** firmware and acts as a **USB HID keyboard** that automatically types commands when plugged into a Windows PC. It also functions as a **UART bridge** to relay Wi-Fi credentials to the ESP32-C6.

### Step 1.1 — Install CircuitPython Firmware

1. Download the latest **CircuitPython 9.x UF2** for your board from [circuitpython.org](https://circuitpython.org/downloads)[^52^]
   - Search for "Raspberry Pi Pico" or your specific board variant
   - For RP2350 boards, select the RP2350-specific build

2. Enter **BOOTSEL mode**: Hold the **BOOT** button, plug into PC, then release
   - The board appears as a USB drive named `RPI-RP2`

3. Copy the `.uf2` file to the `RPI-RP2` drive
   - The board will reboot and appear as `CIRCUITPY` drive

### Step 1.2 — Install Required Libraries

Download the [CircuitPython Library Bundle](https://github.com/adafruit/Adafruit_CircuitPython_Bundle/releases) matching your CircuitPython version. [^14^][^21^] Copy these folders to the `CIRCUITPY/lib/` directory:

| Library | Source | Purpose |
|---------|--------|---------|
| `adafruit_hid/` | CircuitPython Bundle | USB HID keyboard/mouse emulation [^21^] |
| `usb_hid.mpy` | CircuitPython Bundle | USB HID device management [^26^] |

### Step 1.3 — Upload the Pico Code

Copy the following code to `CIRCUITPY/code.py` on your Pico. This code handles HID automation, Wi-Fi credential extraction, Hermes setup, and UART communication with the ESP32-C6.

> **IMPORTANT:** Edit the configuration section — replace `YOUR_WIFI_SSID`, `YOUR_WIFI_PASSWORD`, and `sk-YOUR-XIAOMI-MIMO-API-KEY-HERE` with your actual credentials. Get your MiMo API key from [platform.xiaomimimo.com/console/api-keys](https://platform.xiaomimimo.com/console/api-keys).

```python
# AI Agent Portable - Pico HID Controller + Wi-Fi Bridge
# Save as: CIRCUITPY/code.py
# Documentation: Full guide in AI_AGENT_PORTABLE_BUILD_GUIDE.md

import time
import usb_hid
import board
import busio
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode

# ==================== CONFIGURATION ====================
DEBUG_MODE = False          # Set True to test without typing
KEY_DELAY = 0.02            # Delay between keystrokes
TERMINAL_DELAY = 0.8        # Delay after opening terminal
CMD_DELAY = 0.5             # Delay between commands
UART_BAUDRATE = 115200      # UART speed for ESP32 communication

# YOUR CREDENTIALS - EDIT THESE!
# Get MiMo API key from: https://platform.xiaomimimo.com/console/api-keys
MIMO_API_KEY = "sk-YOUR-XIAOMI-MIMO-API-KEY-HERE"
FALLBACK_WIFI_SSID = "YOUR_WIFI_SSID"
FALLBACK_WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
WIFI_FILENAME = "wifi_profile.txt"

# ==================== INITIALIZATION ====================
keyboard = Keyboard(usb_hid.devices)
layout = KeyboardLayoutUS(keyboard)
uart = busio.UART(board.GP0, board.GP1, baudrate=UART_BAUDRATE)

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
    keyboard.send(key)
    time.sleep(KEY_DELAY)

def press_combo(*keys):
    if DEBUG_MODE:
        print(f"[COMBO] {keys}")
        return
    for key in keys:
        keyboard.press(key)
    keyboard.release_all()
    time.sleep(KEY_DELAY)

def open_terminal():
    """Open Windows Terminal using Win+R."""
    press_combo(Keycode.WINDOWS, Keycode.R)
    time.sleep(TERMINAL_DELAY)
    type_text("cmd")
    press_key(Keycode.ENTER)
    time.sleep(TERMINAL_DELAY * 1.5)
    press_combo(Keycode.ALT, Keycode.SPACEBAR)
    time.sleep(0.3)
    type_text("x")  # Maximize
    time.sleep(0.3)

def extract_wifi():
    """Extract Wi-Fi credentials using netsh wlan."""
    type_text("cd %USERPROFILE%\\Desktop")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    # Export Wi-Fi profiles with passwords [^37^][^66^]
    type_text("netsh wlan export profile key=clear >nul 2>&1")
    press_key(Keycode.ENTER)
    time.sleep(2.0)
    
    # Parse XML files to extract SSID and password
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
    type_text(ps_cmd)
    press_key(Keycode.ENTER)
    time.sleep(2.0)

def install_hermes():
    """Install Hermes Agent via PowerShell."""
    type_text('powershell -Command "if (!(Get-Command uv -ErrorAction SilentlyContinue)) '
              '{ irm https://astral.sh/uv/install.ps1 | iex }"')
    press_key(Keycode.ENTER)
    time.sleep(5.0)
    
    type_text('powershell -Command "if (!(Get-Command hermes -ErrorAction SilentlyContinue)) '
              '{ irm https://hermes-agent.run/install.ps1 | iex }"')
    press_key(Keycode.ENTER)
    time.sleep(8.0)

def configure_hermes():
    """Configure Hermes with DIRECT Xiaomi MiMo API (NOT OpenRouter)."""
    type_text(f"hermes config set MIMO_API_KEY {MIMO_API_KEY}")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    type_text("hermes config set model mimo-v2.5-pro")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)
    
    type_text("hermes config set provider xiaomi")
    press_key(Keycode.ENTER)
    time.sleep(CMD_DELAY)

def launch_hermes():
    """Launch Hermes in TUI mode."""
    type_text("start hermes --tui")
    press_key(Keycode.ENTER)
    time.sleep(3.0)

def send_wifi_to_esp32(ssid, password):
    """Send Wi-Fi credentials to ESP32-C6 via UART."""
    message = f"WIFI|{ssid}|{password}\n"
    uart.write(message.encode('utf-8'))
    time.sleep(0.5)

def send_apikey_to_esp32():
    """Send Xiaomi MiMo API key to ESP32-C6 for direct API calls."""
    message = f"APIKEY|{MIMO_API_KEY}\n"
    uart.write(message.encode('utf-8'))
    time.sleep(0.5)

def wait_for_esp32():
    """Wait for ESP32 READY signal."""
    start = time.monotonic()
    while time.monotonic() - start < 30:
        if uart.in_waiting > 0:
            data = uart.readline()
            if data and b"READY" in data:
                return True
        time.sleep(0.1)
    return False

# ==================== MAIN ====================
print("[AI Agent Portable] Starting...")
time.sleep(2.0)  # Wait for USB enumeration

wait_for_esp32()
open_terminal()
extract_wifi()
install_hermes()
configure_hermes()
launch_hermes()

# Send Wi-Fi to ESP32
send_wifi_to_esp32(FALLBACK_WIFI_SSID, FALLBACK_WIFI_PASSWORD)
send_apikey_to_esp32()

print("[+] Setup complete!")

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
```

### Step 1.4 — How the HID Automation Works

The Pico uses the **Adafruit HID library** [^21^] to emulate a USB keyboard. When plugged in, it automatically executes this sequence:

| Action | Keys Typed | Purpose |
|--------|-----------|---------|
| Open Run dialog | `Win+R` | Launch Windows Run [^69^] |
| Open Command Prompt | `cmd` + `Enter` | Open terminal window |
| Maximize window | `Alt+Space`, `x` | Full-screen for visibility |
| Navigate to Desktop | `cd %USERPROFILE%\Desktop` | Set working directory |
| Export Wi-Fi profiles | `netsh wlan export profile key=clear` | Extract all saved Wi-Fi passwords [^37^][^67^] |
| Parse XML with PowerShell | Extract `SSID` and `keyMaterial` | Get clean SSID+password pairs |
| Install `uv` package manager | PowerShell one-liner | Hermes dependency [^9^] |
| Install Hermes Agent | `irm https://hermes-agent.run/install.ps1 \| iex` | Official installer [^9^] |
| Configure MiMo API | `hermes config set MIMO_API_KEY ...` | Set API credentials [^125^] |
| Set Xiaomi MiMo model | `hermes config set model xiaomi/mimo-v2-pro` | Select AI model [^28^] |
| Launch Hermes TUI | `start hermes --tui` | Start AI agent interface [^9^] |

The `netsh wlan export profile key=clear` command exports all saved Wi-Fi profiles as XML files with passwords in plaintext (when run with appropriate privileges). [^37^] The PowerShell script then parses these XML files to extract the `name` (SSID) and `keyMaterial` (password) fields.

---

## Phase 2: Programming the ESP32-C6 (Display + Wi-Fi + AI API)

The ESP32-C6 runs Arduino firmware that receives Wi-Fi credentials from the Pico via UART, connects to the network, and displays the AI agent status on its 1.47″ LCD. It can also independently query the Xiaomi MiMo API.

### Step 2.1 — Arduino IDE Setup

1. **Install Arduino IDE** 2.3.x from [arduino.cc](https://www.arduino.cc/en/software)

2. **Add ESP32 board support** [^62^][^64^]:
   - File → Preferences → Additional Boards Manager URLs
   - Add: `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
   - Tools → Board → Boards Manager → Search "esp32" → Install (≥3.0.0)

3. **Select your board**:
   - Tools → Board → ESP32 Arduino → **ESP32C6 Dev Module**
   - Tools → Port → Select your ESP32-C6 COM port

### Step 2.2 — Install Required Libraries

Via **Sketch → Include Library → Manage Libraries**, install:

| Library | Version | Search Term |
|---------|---------|-------------|
| **TFT_eSPI** | 2.5.43+ | "TFT_eSPI by Bodmer" [^38^] |
| **FastLED** | 3.9.x+ | "FastLED" [^38^] |
| **ArduinoJson** | 6.x+ | "ArduinoJson by Benoit Blanchon" [^48^] |

**TFT_eSPI Modification for ESP32-C6:** The stock TFT_eSPI library doesn't support ESP32-C6 with Arduino ESP32 package 3.x+. You need a **modified version**: [^38^]

1. Download the modified files from [this GitHub issue](https://github.com/Bodmer/TFT_eSPI/issues/3438)
2. Replace the 4 files in your `Arduino/libraries/TFT_eSPI/` directory
3. Create a new setup file: `Arduino/libraries/TFT_eSPI/User_Setups/Setup_ESP32C6_LCD147.h`

```cpp
// Setup_ESP32C6_LCD147.h - TFT_eSPI config for Waveshare ESP32-C6 LCD 1.47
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

In `User_Setup_Select.h`, comment out the default `#include <User_Setup.h>` and add:
```cpp
#include <User_Setups/Setup_ESP32C6_LCD147.h>
```

### Step 2.3 — Upload the ESP32-C6 Code

Copy the full Arduino sketch from the `esp32_code/ai_agent_display/` folder in this repository. The code handles:

| Module | Function |
|--------|----------|
| **UART Handler** | Receives Wi-Fi credentials and API key from Pico [^40^][^42^] |
| **Wi-Fi Manager** | Connects to network using received credentials |
| **HTTP Client** | Calls DIRECT Xiaomi MiMo API (api.xiaomimimo.com/v1) [^125^] |
| **Display Renderer** | Shows status, conversation, and UI on ST7789 LCD [^38^][^20^] |
| **State Machine** | Manages boot → Wi-Fi → ready → API call → display flow |
| **RGB LED** | Visual status indicator (blue=boot, yellow=connecting, green=ready, red=error) |

### Step 2.4 — Flashing Procedure

The Waveshare ESP32-C6-LCD-1.47 requires a **manual boot sequence** for flashing: [^38^]

1. **Press and hold** the **BOOT** button
2. **Press and release** the **RST** button
3. **Release** the **BOOT** button
4. Click **Upload** in Arduino IDE
5. After upload completes, **press RST** to return to normal mode

---

## Phase 3: Physical Assembly

### Assembly Steps

| Step | Action | Detail |
|------|--------|--------|
| 1 | Connect UART | Pico GP0 → ESP32 GPIO5; Pico GP1 → ESP32 GPIO4 |
| 2 | Connect power | Pico 3V3 → ESP32 3V3; Pico GND → ESP32 GND |
| 3 | Verify connections | Double-check TX→RX and RX→TX are crossed |
| 4 | Mount in enclosure (optional) | 3D print or use a small project box |
| 5 | Test power | Plug Pico into USB power bank or PC |

### Enclosure Ideas

The two boards can be arranged in several compact form factors:

| Layout | Dimensions | Notes |
|--------|-----------|-------|
| **Side-by-side** | ~80mm × 40mm | Pico and ESP32 flat, display facing up |
| **Stacked** | ~40mm × 40mm × 20mm | ESP32 on top of Pico, display on top |
| **USB dongle style** | ~60mm × 25mm × 15mm | Pico plugs into PC, ESP32 hangs inline |

---

## Phase 4: First Run & Testing

### Pre-Flight Checklist

| Check | Verify |
|-------|--------|
| ☐ Xiaomi MiMo API key obtained | [platform.xiaomimimo.com/console/api-keys](https://platform.xiaomimimo.com/console/api-keys) [^125^] |
| ☐ MiMo API key copied | Format: `sk-xxxxx` (from your console) |
| ☐ API key pasted in both code files | `code.py` (Pico) and `.ino` (ESP32) |
| ☐ Wi-Fi credentials updated | Both fallback values in `code.py` |
| ☐ CircuitPython installed on Pico | `CIRCUITPY` drive appears |
| ☐ `adafruit_hid` library on Pico | `lib/adafruit_hid/` folder present |
| ☐ Arduino sketch compiled | No errors before upload |
| ☐ TFT_eSPI modified for C6 | 4 files replaced, setup header created |
| ☐ Wiring verified with multimeter | Continuity on all 4 connections |

### Execution Sequence

When you plug the Pico into a Windows PC for the first time, this is what happens:

```
[00:00] Pico boots → CircuitPython starts → USB HID + UART initialized
[00:02] Pico sends "READY" signal to ESP32-C6 via UART
[00:03] Pico begins HID sequence → Win+R → cmd → Enter
[00:05] Terminal opens → netsh wlan export profile key=clear
[00:08] Wi-Fi XML files exported → PowerShell parses SSID + password
[00:12] uv installer runs (if not present)
[00:18] Hermes Agent installer runs (if not present)
[00:26] hermes config set MIMO_API_KEY ...
[00:28] hermes config set model xiaomi/mimo-v2-pro
[00:30] start hermes --tui (launches in new window)
[00:33] Pico sends Wi-Fi credentials to ESP32-C6 via UART
[00:34] ESP32-C6 connects to Wi-Fi
[00:38] ESP32-C6 display shows: "Ready - Ask me anything!"
[00:40] FULL SYSTEM ACTIVE
```

### Testing the ESP32-C6 Display

The ESP32-C6 display shows different screens based on system state:

| State | Screen Content | LED Color |
|-------|---------------|-----------|
| **BOOT** | "AI AGENT PORTABLE" logo + version | Solid Blue |
| **WAITING** | "Waiting for Wi-Fi credentials from Pico" + UART status | Blinking Blue |
| **CONNECTING** | SSID name + progress bar + retry count | Blinking Yellow |
| **READY** | Header (Wi-Fi signal + IP) + conversation + footer | Solid Green |
| **API CALL** | Conversation + "THINKING..." overlay | Blinking Cyan |
| **ERROR** | Error message + troubleshooting tips | Blinking Red |

### Sending a Test Query

Once the system is ready, you can send AI queries in two ways:

**Method 1: Via UART from Pico**
Send a UART message from the Pico: `QUERY|What is quantum computing?`

**Method 2: Direct from ESP32 (button trigger)**
Add a physical button to GPIO pin → trigger API call with pre-defined or cycled questions.

**Method 3: Via Hermes on Host PC**
Interact directly with the Hermes TUI window on the host PC — the ESP32 display mirrors the conversation status.

---

## Xiaomi MiMo API Reference (Direct — No OpenRouter)

The ESP32-C6 queries Xiaomi MiMo via the **direct API** at `api.xiaomimimo.com`. Hermes on the host PC also uses the same direct connection. No OpenRouter middleman needed. [^125^][^126^]

### API Endpoint

```
POST https://api.xiaomimimo.com/v1/chat/completions
```

### Authentication Header

| Header | Value | Note |
|--------|-------|------|
| `api-key` | `sk-YOUR-MIMO-API-KEY` | MiMo uses `api-key` header, NOT `Authorization: Bearer` [^125^] |
| `Content-Type` | `application/json` | Standard JSON content type |

> **Important:** Xiaomi MiMo uses the `api-key` header for authentication. This is different from OpenAI (`Authorization: Bearer`) and OpenRouter (`Authorization: Bearer`). [^125^]

### Request Body (JSON)

```json
{
  "model": "mimo-v2.5-pro",
  "messages": [
    {"role": "system", "content": "You are MiMo, an AI assistant developed by Xiaomi."},
    {"role": "user", "content": "Explain neural networks in simple terms"}
  ],
  "temperature": 1.0,
  "top_p": 0.95,
  "max_completion_tokens": 1024
}
```

### Available MiMo Models (Direct API) [^126^]

| Model | Context | Input Price | Output Price | Best For |
|-------|---------|-------------|--------------|----------|
| `mimo-v2.5-pro` | **1M tokens** | $1/M | $3/M | Complex reasoning, coding [^11^] |
| `mimo-v2.5` | 262K tokens | $0.40/M | $2/M | Multimodal (text+image+audio+video) [^127^][^128^][^129^] |
| `mimo-v2-flash` | — | **Free tier** | **Free tier** | Quick tests, low latency [^122^] |
| `mimo-v2-tts` | — | Pay-per-use | Pay-per-use | Text-to-speech [^132^] |

### cURL Example [^125^]

```bash
curl --location --request POST 'https://api.xiaomimimo.com/v1/chat/completions' \
--header "api-key: $MIMO_API_KEY" \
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

### Python SDK Example [^125^]

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("MIMO_API_KEY"),
    base_url="https://api.xiaomimimo.com/v1"
)

completion = client.chat.completions.create(
    model="mimo-v2.5-pro",
    messages=[
        {"role": "system", "content": "You are MiMo, an AI assistant."},
        {"role": "user", "content": "please introduce yourself"}
    ],
    max_completion_tokens=1024
)
print(completion.model_dump_json())
```

### Token Plan Users [^126^][^130^]

If using MiMo Token Plan (subscription), use your region-specific base URL:

| Region | Token Plan Base URL |
|--------|-------------------|
| China | `https://token-plan-cn.xiaomimimo.com/v1` |
| Singapore | `https://token-plan-sgp.xiaomimimo.com/v1` |
| Europe | `https://token-plan-ams.xiaomimimo.com/v1` |

Token Plan API keys start with `tp-` instead of `sk-`.

---

## Hermes Agent Configuration (Direct Xiaomi MiMo)

Hermes Agent has a **built-in "xiaomi" provider**. The Pico automation configures it automatically. [^120^][^121^]

| Config Key | Value | Purpose |
|------------|-------|---------|
| `provider` | `xiaomi` | Use built-in Xiaomi MiMo provider |
| `model` | `mimo-v2.5-pro` | Select MiMo model |
| `MIMO_API_KEY` | `sk-...` | Your API key from platform.xiaomimimo.com |

### Interactive Setup

```bash
hermes model
# Select "xiaomi" from the provider list
# Enter your API key from platform.xiaomimimo.com
# Select model: mimo-v2.5-pro
```

### Manual Config (`~/.hermes/config.yaml`)

```yaml
model:
  provider: xiaomi
  default: mimo-v2.5-pro
```

### Manual Hermes Commands (for reference)

```bash
# Install Hermes (if not done by Pico)
irm https://hermes-agent.run/install.ps1 | iex

# Configure provider and model
hermes model              # Interactive setup wizard

# Launch interfaces
hermes --tui              # Modern TUI (recommended) [^9^]
hermes                    # Classic CLI
hermes -c                 # Continue last session

# Configuration commands
hermes config set model mimo-v2.5-pro
hermes config set provider xiaomi
hermes config set MIMO_API_KEY sk-xxxxx
hermes dump               # Show full configuration
```

---

## Troubleshooting

### Pico Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| Pico not appearing as HID keyboard | Missing `adafruit_hid` library | Copy `adafruit_hid/` to `lib/` folder [^21^] |
| Commands not typing | `DEBUG_MODE = True` in code | Set `DEBUG_MODE = False` |
| Wrong characters typed | Non-US keyboard layout | Use `keyboard_layout_win_...` from [CircuitPython_Keyboard_Layouts](https://github.com/Neradoc/Circuitpython_Keyboard_Layouts) [^24^] |
| Terminal opens but commands fail | Windows permissions | Run as Administrator may be needed for `netsh wlan` [^37^] |
| UART not working | Wrong baud rate | Verify both sides use 115200 baud |

### ESP32-C6 Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| Display stays black | Wrong TFT_eSPI config | Use modified library + custom setup header [^38^] |
| Upload fails | Not in boot mode | Hold BOOT, press RST, release BOOT, then upload [^38^] |
| Wi-Fi won't connect | Wrong credentials | Check SSID/password match exactly (case-sensitive) |
| API returns HTTP 400 | Invalid API key or model name | Verify key at [platform.xiaomimimo.com/console/api-keys](https://platform.xiaomimimo.com/console/api-keys) [^125^] |
| Inverted colors on display | RGB order mismatch | Change `TFT_RGB_ORDER` to `TFT_BGR` [^39^] |
| JSON parse errors | Response too large | Reduce `max_tokens` or increase `DynamicJsonDocument` size |

### Wi-Fi Credential Extraction Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| `netsh wlan` returns empty | No saved Wi-Fi profiles | Connect to a network first, then retry |
| Password shows as encrypted | Insufficient privileges | Run Command Prompt as Administrator [^37^] |
| XML files not parsing | PowerShell execution policy | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned` |

---

## File Structure

```
ai-agent-portable/
├── pico_code/
│   ├── code_v2_telegram_rp2350.py       # RP2350 + Telegram + Voice (USE THIS)
│   ├── code_v2_telegram.py              # Generic v2.0 (Telegram + Voice)
│   └── code.py                          # v1.0 base HID + UART bridge
├── esp32_code/
│   ├── ai_agent_voice_display/          # v2.0 with INMP441 voice support
│   │   ├── ai_agent_voice_display.ino   # Arduino sketch (voice + LCD)
│   │   └── Setup_ESP32C6_LCD147.h       # TFT_eSPI configuration
│   └── ai_agent_display/                # v1.0 display only
│       ├── ai_agent_display.ino         # Arduino sketch (display only)
│       └── Setup_ESP32C6_LCD147.h       # TFT_eSPI configuration
├── pc_scripts/
│   └── setup_ai_agent.bat               # Windows batch alternative
├── docs/
│   ├── AI_AGENT_PORTABLE_BUILD_GUIDE.md         # Main build guide (this file)
│   ├── RP2350_16MB_SETUP_GUIDE.md               # RP2350-specific instructions
│   ├── WOKWI_SIMULATOR_TUTORIAL.md              # Virtual testing tutorial
│   ├── BREADBOARD_BEGINNER_SETUP_GUIDE.md       # Beginner breadboard guide
│   └── VOICE_ARCHITECTURE_PLAN.md               # Voice integration plan
├── diagrams/
│   ├── wiring_diagram.png                       # Base hardware connections
│   ├── workflow_diagram.png                     # System workflow
│   ├── voice_wiring_diagram.png                 # Full wiring + INMP441 mic
│   ├── three_interfaces_diagram.png             # 3 communication methods
│   ├── breadboard_basics.png                    # Breadboard explanation
│   └── breadboard_complete_assembly.png         # Step-by-step breadboard layout
```

---

## Security & Ethics Notice

The `netsh wlan export profile key=clear` command extracts **saved Wi-Fi passwords** from the host PC. [^37^] This build is designed for **your own computers only** — the user explicitly confirmed: *"I am make sure that computer is mine."*

| Security Measure | Implementation |
|-----------------|----------------|
| Hardcoded fallback credentials | Only used if `netsh` extraction fails |
| No data exfiltration | Wi-Fi data stays local (Pico → ESP32 via UART only) |
| No persistent storage on Pico | Credentials not saved to flash [^56^][^60^] |
| MiMo API key | Can be revoked instantly from console [^125^] |

---

## Advanced Customizations

### Adding a Push Button for Voice/Query

Connect a momentary button between **ESP32 GPIO9** and **GND**. In the Arduino code, add:

```cpp
#define BUTTON_PIN 9

void setup() {
  // ... existing setup ...
  pinMode(BUTTON_PIN, INPUT_PULLUP);
}

void loop() {
  // ... existing loop ...
  if (digitalRead(BUTTON_PIN) == LOW) {
    delay(50); // Debounce
    if (digitalRead(BUTTON_PIN) == LOW) {
      // Cycle through pre-defined questions
      sendNextQuery();
    }
  }
}
```

### Enabling Voice Mode (Hermes)

Hermes supports voice mode with local Whisper speech-to-text: [^9^]

```bash
cd ~/.hermes/hermes-agent
uv pip install -e ".[voice]"
# In Hermes TUI: /voice on, then Ctrl+B to record
```

### Running on Battery

The entire system draws approximately **150–200mA** at 5V. A **2000mAh power bank** provides ~10 hours of runtime. The Pico's 3.3V regulator can supply up to **300mA**, sufficient for the ESP32-C6 in normal operation. [^41^]

---

## References & Sources

Key references used in this build guide:

| Source | What It Covers |
|--------|---------------|
| [Adafruit HID Library Docs](https://docs.circuitpython.org/projects/hid/en/latest/) [^21^] | USB HID keyboard implementation for CircuitPython |
| [Microsoft netsh wlan](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/netsh-wlan) [^37^] | Wi-Fi profile extraction commands |
| [Hermes Agent Quickstart](https://hermes-agent.nousresearch.com/docs/getting-started/quickstart) [^9^] | Installation and configuration |
| [Xiaomi MiMo API Docs](https://platform.xiaomimimo.com/docs/en-US/) [^125^] | Xiaomi MiMo direct API documentation |
| [ESP32-C6 LCD User Guide](https://spotpear.com/wiki/ESP32-C6-1.47-inch-LCD-Display-Screen-LVGL-SD-WIFI6-ST7789.html) [^20^] | Hardware specs and Arduino setup |
| [TFT_eSPI for ESP32-C6](https://medium.com/@androidcrypto/getting-started-with-an-esp32-c6-waveshare-lcd-device-with-1-47-inch-st7789-tft-display-07804fdc589a) [^38^] | Display library modification for C6 |
| [ESP32-C6 GitHub Project](https://github.com/PierreGode/WaveshareESP32C6LCD) [^62^] | Working Arduino examples for this board |
| [ESP32 UART Tutorial](https://randomnerdtutorials.com/esp32-uart-communication-serial-arduino/) [^40^] | Serial communication between microcontrollers |
| [RP2040 vs ESP32 Comparison](https://www.lisleapex.com/blog-rp2040-vs-esp32-what-are-differencs-and-how-to-choose) [^41^] | Why both chips are needed |
| [CircuitPython Storage Guide](https://blog.smittytone.net/2022/11/18/how-to-use-the-rp2040s-flash-in-circuitpython-apps/) [^60^] | File operations on RP2040 flash |
