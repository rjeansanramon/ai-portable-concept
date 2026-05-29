# RP2350 16MB USB Dongle — Setup Guide

This guide covers the specific steps for using the **RP2350 16MB Flash USB Dongle** board as the HID keyboard brain for the AI Agent Portable project. The RP2350 is software-compatible with the RP2040 but offers significant performance and storage upgrades.

---

## RP2350 vs RP2040: What's Different

| Feature | RP2040 (Original Pico) | RP2350 (Your Board) | Impact |
|---------|------------------------|---------------------|--------|
| **CPU Cores** | Dual Cortex-M0+ @ 133MHz | Dual Cortex-M33 @ 150MHz | **~13% faster clock, much more capable cores** [^98^] |
| **SRAM** | 264KB | **520KB** | **2x RAM — more buffer space for UART/HID** [^99^] |
| **Flash** | 2MB (typical) | **16MB QSPI** | **8x storage — ~14MB usable for Python code** [^106^] |
| **GPIO** | 30 pins | 30 pins | **Same pinout — GP0/GP1 UART unchanged** [^98^] |
| **PIO** | 8 state machines | 12 state machines | More custom peripheral flexibility |
| **Security** | None | TrustZone, SHA-256, TRNG | Better for production use |
| **CircuitPython** | 8.x/9.x | **10.x (RP2350 build)** | Download RP2350-specific firmware |
| **USB HID** | USB 1.1 Device | USB 1.1 Device | **Identical — same `adafruit_hid` library** [^105^] |
| **Code Compatibility** | — | Software-compatible | **Same Python code runs on both** [^99^] |

The key takeaway: **your RP2350 code is the same as RP2040 code**, but you get more RAM, more flash, and faster execution. [^99^][^105^]

---

## Step 1: Download CircuitPython for RP2350

Your USB dongle board is a generic RP2350 board, so use the **Raspberry Pi Pico 2** CircuitPython firmware (the Pico 2 uses the same RP2350 chip).

### Download Options

| Source | URL | Notes |
|--------|-----|-------|
| **Pico 2 (Official)** | [circuitpython.org/board/raspberry_pi_pico2](https://circuitpython.org/board/raspberry_pi_pico2/) | Recommended — most compatible [^105^] |
| **Waveshare RP2350-Zero** | [circuitpython.org/board/waveshare_rp2350_zero](https://circuitpython.org/board/waveshare_rp2350_zero/) | Alternative if Pico 2 doesn't work [^97^] |

### Flashing Procedure

1. **Hold the BOOT button** on your RP2350 USB dongle
2. **Plug it into your PC** via the USB-A connector
3. **Release the BOOT button**
4. A drive named `RPI-RP2` will appear in File Explorer
5. **Drag the `.uf2` file** onto the `RPI-RP2` drive
6. The board will automatically reboot and appear as `CIRCUITPY`

> **RP2350 Bootloader:** The RP2350 has a permanent ROM USB UF2 bootloader, just like the RP2040. Hold BOOT during power-on to enter bootloader mode. [^105^][^106^]

---

## Step 2: Install Libraries on CIRCUITPY Drive

With **16MB of flash**, you have plenty of space for libraries. The `CIRCUITPY` drive will show approximately **14MB of free space** after flashing CircuitPython. [^106^]

### Required Libraries

Download the [CircuitPython Library Bundle](https://github.com/adafruit/Adafruit_CircuitPython_Bundle/releases) that matches your CircuitPython version (10.x for RP2350). Copy these folders to `CIRCUITPY/lib/`:

```
CIRCUITPY/
├── code.py                    ← Main script (your AI agent code)
├── lib/
│   ├── adafruit_hid/          ← USB HID keyboard/mouse
│   │   ├── __init__.mpy
│   │   ├── keyboard.mpy
│   │   ├── keyboard_layout_us.mpy
│   │   ├── keycode.mpy
│   │   └── ...
│   └── usb_hid.mpy            ← USB HID device management
└── ... (14MB free space for more!)
```

### Optional: Using circup (Recommended)

```bash
pip install circup
circup install adafruit_hid
```

This automatically downloads and installs the correct library versions for your CircuitPython build. [^97^]

---

## Step 3: Pinout Confirmation

Your RP2350 USB dongle board uses the **same GPIO pin numbering** as the Raspberry Pi Pico / Pico 2. The critical pins for this project:

| Function | Pin Name | Location | Connected To |
|----------|----------|----------|--------------|
| **UART0 TX** | **GP0** | Left side, pin 1 | ESP32 GPIO5 (RX) |
| **UART0 RX** | **GP1** | Left side, pin 2 | ESP32 GPIO4 (TX) |
| **3.3V Out** | **3V3(OUT)** | Left side, pin 36 | ESP32 3V3 (power) |
| **Ground** | **GND** | Left side, pin 38 | ESP32 GND |
| **USB D+** | — | USB-A plug | Host PC |
| **USB D-** | — | USB-A plug | Host PC |
| **5V In** | **VSYS** | From USB | Onboard 3.3V regulator |

> **Note:** The exact physical pin positions may vary depending on your specific USB dongle board layout, but the **GP0/GP1 UART pins are always in the same location** on RP2350/RP2040 chips.

### RP2350 GPIO Quick Reference

```
                    [USB-A PLUG]
                         │
    GP0 (UART0 TX)  ─────┼─────→ ESP32 GPIO5
    GP1 (UART0 RX)  ─────┼─────← ESP32 GPIO4
    GND             ─────┼─────→ ESP32 GND
    3V3(OUT)        ─────┼─────→ ESP32 3V3
                         │
    [Other GPIOs for future expansion]
```

---

## Step 4: Upload Code

Copy the RP2350-specific code to your board:

```bash
# Copy to CIRCUITPY drive
copy pico_code/code_v2_telegram_rp2350.py X:\code.py
```

(Replace `X:` with your CIRCUITPY drive letter)

### Code Configuration

Edit these lines in `code.py` before copying:

```python
# Required - Get from platform.xiaomimimo.com/console/api-keys
MIMO_API_KEY = "sk-YOUR-XIAOMI-MIMO-API-KEY-HERE"

# Required for Telegram - Get from @BotFather
TELEGRAM_BOT_TOKEN = "123456789:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TELEGRAM_CHAT_ID = "987654321"

# Wi-Fi fallback (if netsh extraction fails)
FALLBACK_WIFI_SSID = "YOUR_WIFI_SSID"
FALLBACK_WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
```

---

## 16MB Flash: What It Means for You

Your RP2350's **16MB flash** provides significant advantages over a standard 2MB RP2040:

| Use Case | 2MB RP2040 | 16MB RP2350 (Your Board) |
|----------|-----------|--------------------------|
| CircuitPython firmware | ~1MB | ~1.5MB |
| Available for user code | ~1MB | **~14.5MB** [^106^] |
| Library storage | Limited | **Unlimited for this project** |
| Future expansion | Tight | **Plenty of room** |
| Data logging | Minimal | **Can log UART data to flash** |
| Multiple script versions | No space | **Can store backup scripts** |

### Bonus: Store Wi-Fi Profiles on Flash

With 16MB, you can optionally store Wi-Fi credentials directly on the RP2350 flash (instead of just sending them to the ESP32). This enables a **standalone mode** where the RP2350 remembers networks across power cycles:

```python
# Optional: Save Wi-Fi to RP2350 flash
import storage

# Mount filesystem read-write (requires special boot.py setup)
# Then save credentials as JSON
```

> **Note:** This requires a `boot.py` that mounts the filesystem as writable. See CircuitPython documentation for details.

---

## Wiring Diagram (RP2350 + ESP32-C6 + INMP441)

Same connections as the RP2040 version — the pinout is identical:

```
┌─────────────────────────────────────────────────────────────────┐
│                    RP2350 16MB USB DONGLE                       │
│                                                                 │
│  [USB-A] ───────→ Host PC (HID Keyboard + 5V Power)            │
│                                                                 │
│  GP0 (TX)  ─────→ ESP32 GPIO5 (RX)   [UART data to ESP32]      │
│  GP1 (RX)  ←───── ESP32 GPIO4 (TX)   [UART data from ESP32]    │
│  3V3       ─────→ ESP32 3V3          [Power ESP32]             │
│  GND       ─────→ ESP32 GND          [Common ground]           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

For the full wiring including INMP441 microphone, see `voice_wiring_diagram.png`.

---

## Testing Your RP2350

After flashing CircuitPython and copying the code:

1. **Eject** the CIRCUITPY drive safely
2. **Unplug** the RP2350 from your PC
3. **Wire** the 4 UART/power connections to the ESP32-C6
4. **Plug** the RP2350 into a Windows PC USB port
5. **Watch** the magic happen:
   - LED should blink 3 times (startup)
   - Terminal should open automatically
   - Commands should type out
   - Hermes should install and launch

### Debug Mode

If you want to test without actually typing on a PC:

```python
# In code.py, set this before running:
DEBUG_MODE = True
```

This prints what WOULD be typed to the serial console instead of sending HID keystrokes. Connect to the RP2350's USB serial port at 115200 baud to see the output.

---

## Troubleshooting RP2350-Specific Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| `RPI-RP2` drive doesn't appear | BOOT button not held during plug-in | Hold BOOT firmly, then plug in [^105^] |
| `CIRCUITPY` doesn't appear after flashing | Wrong firmware (RP2040 instead of RP2350) | Download RP2350-specific .uf2 |
| Code runs slower than expected | Using RP2040 CircuitPython on RP2350 | Reflash with RP2350 build |
| LED doesn't blink | LED on different pin | Code tries LED, GP25, GP6 automatically |
| UART not working | GP0/GP1 used for something else | Verify no other code uses those pins |
| Library import error | Wrong CircuitPython version | Download bundle matching your CP version |

---

## Performance Notes

The RP2350's improvements directly benefit this project:

| Metric | RP2040 | RP2350 (Your Board) | Benefit |
|--------|--------|---------------------|---------|
| UART buffering | Limited by 264KB RAM | **520KB RAM = larger buffers** | More reliable ESP32 comms |
| HID typing speed | Same | Same | USB HID is protocol-limited |
| Code execution | 133MHz M0+ | **150MHz M33** | Faster string processing |
| Flash writes | Limited | **16MB = worry-free** | Can log data, store configs |
| Boot time | ~2s | **~1.5s** | Faster enumeration |

The **520KB SRAM** is particularly useful if you want to add features like:
- Larger UART buffers for faster ESP32 communication
- Storing multiple Wi-Fi profiles
- Buffering debug logs before sending

---

## References

| Source | Information |
|--------|-------------|
| [RP2350 Technical Comparison](https://news.sparkfun.com/11692) [^98^] | SparkFun's RP2350 vs RP2040 breakdown |
| [RP2350 Wikipedia](https://en.wikipedia.org/wiki/RP2350) [^99^] | Full chip specifications |
| [CircuitPython Pico 2](https://circuitpython.org/board/raspberry_pi_pico2/) [^105^] | Firmware download for RP2350 |
| [Adafruit Feather RP2350 Docs](https://learn.adafruit.com/adafruit-feather-rp2350/circuitpython-documentation) [^107^] | CircuitPython on RP2350 |
| [RP2350 Keyboard Interceptor](https://github.com/daifukusensei/rp2350a-keyboard-interceptor) [^97^] | RP2350 USB HID project example |
| [Pico Plus 2 with RP2350](https://circuitpython.org/board/pimoroni_pico_plus2/) [^101^] | Alternative board with PSRAM support |
