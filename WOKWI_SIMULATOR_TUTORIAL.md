# Wokwi Simulator Tutorial — Test Before You Build

[Wokwi](https://wokwi.com/) is a **free online simulator** where you can build and test your entire circuit virtually before touching any real hardware. It supports the RP2040/RP2350, ESP32-C6, displays, buttons, LEDs, and more. This tutorial walks you through setting up each part of the AI Agent Portable project in Wokwi. [^110^][^114^]

---

## Why Use Wokwi First?

| Benefit | Explanation |
|---------|-------------|
| **No hardware needed** | Test everything with just a web browser |
| **No risk of damage** | Can't burn out components in simulation |
| **Instant feedback** | See results immediately — no flashing wait times |
| **Debug easily** | Add serial prints, pause execution, inspect pins |
| **Free** | No account required (but recommended for saving) [^114^] |

---

## Part 1: Wokwi Basics (5 minutes)

### Opening Wokwi

1. Go to **[wokwi.com](https://wokwi.com/)**
2. Click **"Start from Scratch"** or select **"Raspberry Pi Pico"** template
3. You will see a split screen: **code editor on the left**, **circuit diagram on the right**

### The Interface

| Area | What It Does |
|------|-------------|
| **Left panel** | Write code (MicroPython, Arduino C, CircuitPython) |
| **Right panel** | Build circuit — drag components, draw wires |
| **Green Play button (▶)** | Start/stop the simulation |
| **Serial Monitor** | View debug output from your code |
| **diagram.json tab** | Edit circuit components programmatically |

### Adding Components

Click the **"+" button** at the top of the diagram panel. Search for:

| Component | Search Term |
|-----------|-------------|
| Raspberry Pi Pico | "pico" |
| ESP32-C6 DevKit | "esp32-c6" |
| Breadboard (small) | "breadboard" |
| Breadboard (half) | "breadboard-half" |
| LED | "led" |
| Push Button | "pushbutton" |
| Resistor | "resistor" |

### Drawing Wires

1. **Click** on a pin — a wire starts
2. **Click** on a breadboard hole or another pin — wire connects
3. **Press number keys (0-9)** while wiring to change wire color:
   - `0` = Black, `1` = Brown, `2` = Red, `3` = Orange, `4` = Yellow
   - `5` = Green, `6` = Blue, `7` = Purple, `8` = Gray, `9` = White

### Keyboard Shortcuts [^110^]

| Key | Action |
|-----|--------|
| `R` | Rotate selected component |
| `D` | Duplicate selected component |
| `Delete` | Delete selected component |
| `Esc` | Cancel wiring / close menu |
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `Space` | Start/stop simulation |

---

## Part 2: Project 1 — Blink the Onboard LED (RP2350 Test)

This verifies your RP2350 code runs correctly in Wokwi before adding complexity.

### Step 1: Create New Project

1. Go to [wokwi.com/projects/new/micropython-pi-pico](https://wokwi.com/projects/new/micropython-pi-pico)
2. A Pico board appears on the diagram — **right-click it → Delete**
3. Click **"+" → search "pico" → add "Raspberry Pi Pico"** (this gives you the non-W version)

### Step 2: Add LED and Resistor

1. Click **"+" → search "led" → add "Red LED"**
2. Click **"+" → search "resistor" → add "Resistor"**
3. Click the resistor → in the properties panel, set **"Resistance" to "220"**

### Step 3: Wire the Circuit

| From | To | Wire Color |
|------|-----|-----------|
| Pico **GP25** (LED pin) | Resistor leg 1 | Green |
| Resistor leg 2 | LED **Anode** (longer leg) | Green |
| LED **Cathode** (shorter leg) | Pico **GND** | Black |

### Step 4: Write the Code

Replace the contents of `main.py` with:

```python
from machine import Pin
import time

# GP25 is the onboard LED on Pico/Pico2
led = Pin(25, Pin.OUT)

while True:
    led.value(1)   # LED ON
    time.sleep(0.5)
    led.value(0)   # LED OFF
    time.sleep(0.5)
```

### Step 5: Run It

Click the **green Play button (▶)**. The LED should blink on and off every half second.

**If it works → your RP2350 simulation is working!** If not, check:
- Is the LED polarity correct? (Anode = longer leg)
- Is the resistor value set to 220Ω?
- Is GP25 the correct pin? (Some boards use different pins for the LED)

---

## Part 3: Project 2 — UART Communication Test (RP2350 ↔ ESP32-C6)

This simulates the **UART communication** between your RP2350 and ESP32-C6 — the core of the project.

### Step 1: Set Up the Diagram

Create a new project: [wokwi.com/projects/new/micropython-pi-pico](https://wokwi.com/projects/new/micropython-pi-pico)

**Delete the default Pico** and add these components via the **"+" menu**:

| Component | Search Term | Quantity |
|-----------|-------------|----------|
| Raspberry Pi Pico | "pico" | 1 |
| ESP32-C6 DevKit | "esp32-c6" | 1 |
| Breadboard (Half) | "breadboard-half" | 1 |

### Step 2: Arrange on Breadboard

1. Place the **breadboard** in the center
2. Place the **Pico** straddling the top of the breadboard (USB facing left)
3. Place the **ESP32-C6** to the right of the breadboard

### Step 3: Wire UART Connection

This is the **exact same wiring** as your real project:

| Pico Pin | →/← | ESP32-C6 Pin | Wire Color | Purpose |
|----------|-----|--------------|-----------|---------|
| **GP0** (UART0 TX) | → | **GPIO5** | Orange | Data TO ESP32 |
| **GP1** (UART0 RX) | ← | **GPIO4** | Orange | Data FROM ESP32 |
| **3V3** | → | **3V3** | Red | Power |
| **GND** | → | **GND** | Black | Ground |

**In Wokwi:** Click on a pin, then click on the target pin to draw a wire.

### Step 4: Pico Code (Transmitter)

Replace `main.py` for the Pico:

```python
from machine import Pin, UART
import time

# UART0 on GP0 (TX) and GP1 (RX)
uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1))

# Onboard LED for status
led = Pin(25, Pin.OUT)

print("[Pico] UART Test Started")

while True:
    message = "HELLO_FROM_PICO\n"
    uart.write(message)
    print("[Pico TX] Sent:", message.strip())
    
    led.value(1)
    time.sleep(0.2)
    led.value(0)
    time.sleep(1.8)
```

### Step 5: ESP32-C6 Code (Receiver)

Click the **ESP32-C6** in the diagram, then click the **"Code"** tab. Replace with:

```cpp
#include <HardwareSerial.h>

HardwareSerial picoSerial(1);  // UART1

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  // UART1: RX=GPIO5, TX=GPIO4
  picoSerial.begin(115200, SERIAL_8N1, 5, 4);
  
  Serial.println("[ESP32] UART Test Started");
  Serial.println("[ESP32] Listening on GPIO5 (RX) from Pico GP0 (TX)");
}

void loop() {
  while (picoSerial.available() > 0) {
    String msg = picoSerial.readStringUntil('\n');
    msg.trim();
    if (msg.length() > 0) {
      Serial.print("[ESP32 RX] Received: ");
      Serial.println(msg);
    }
  }
  delay(10);
}
```

### Step 6: Run the Simulation

1. Click **▶ Play**
2. Open the **Serial Monitor** (icon in the top right)
3. Select the **ESP32-C6** from the dropdown
4. You should see:
   ```
   [ESP32] UART Test Started
   [ESP32] Listening on GPIO5 (RX) from Pico GP0 (TX)
   [ESP32 RX] Received: HELLO_FROM_PICO
   [ESP32 RX] Received: HELLO_FROM_PICO
   ...
   ```

**This proves UART communication works!** The same wiring will work on your real hardware.

---

## Part 4: Project 3 — Push Button Input (Voice Trigger Test)

Test the push-to-talk button behavior before wiring it in real life.

### Diagram Setup

Add to your existing Project 2:

| Component | Search | Placement |
|-----------|--------|-----------|
| Push Button | "pushbutton" | On breadboard, right side |

### Wiring

| From | To | Color |
|------|-----|-------|
| ESP32 **GPIO9** | Pushbutton leg 1 | Yellow |
| Pushbutton leg 2 | **GND** rail | Black |

### ESP32 Code (Button Test)

```cpp
#include <HardwareSerial.h>

#define BUTTON_PIN 9

HardwareSerial picoSerial(1);

void setup() {
  Serial.begin(115200);
  picoSerial.begin(115200, SERIAL_8N1, 5, 4);
  
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  
  Serial.println("[ESP32] Button Test - Press the button!");
}

void loop() {
  if (digitalRead(BUTTON_PIN) == LOW) {
    Serial.println("[ESP32] BUTTON PRESSED!");
    picoSerial.println("BUTTON:PRESSED");
    delay(200);  // Debounce
  }
  delay(10);
}
```

### Testing

1. Click **▶ Play**
2. In the diagram, **click the push button** with your mouse
3. The Serial Monitor should show: `[ESP32] BUTTON PRESSED!`

**In the real build:** You physically press the button instead of clicking it in Wokwi.

---

## Part 5: Project 4 — Full AI Agent Simulation (Text Output Only)

Wokwi can't simulate Wi-Fi, HTTP APIs, or the LCD display, but we can test the **core logic flow**:

1. Pico sends "setup complete" message
2. ESP32 receives it and displays status
3. Button press triggers a "voice query"
4. ESP32 processes and shows a mock response

### Pico Code (Full Simulation)

```python
from machine import Pin, UART
import time

uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1))
led = Pin(25, Pin.OUT)

print("[AI Agent Portable] Starting...")
time.sleep(1)

# Phase 1: Send READY
uart.println("READY:ESP32-C6-Voice-v2.0")
print("[Pico] Sent READY to ESP32")

# Phase 2: Simulate Wi-Fi extraction
print("[Pico] Simulating: Opening terminal, extracting Wi-Fi...")
time.sleep(2)

# Phase 3: Send Wi-Fi credentials
uart.println("WIFI|MyHomeWiFi|my_password_123")
print("[Pico] Sent Wi-Fi credentials")
time.sleep(1)

# Phase 4: Send API key
uart.println("APIKEY|sk-or-v1-demo-key-12345")
print("[Pico] Sent Xiaomi MiMo API key")
time.sleep(1)

# Phase 5: Send Telegram status
uart.println("STATUS|Telegram Bot Active|Bot:123456")
print("[Pico] Sent Telegram status")

print("[Pico] Setup complete! Monitoring UART...")

# Monitor for ESP32 responses
while True:
    if uart.any():
        data = uart.read()
        if data:
            try:
                print("[Pico RX]", data.decode().strip())
            except:
                pass
    led.value(1)
    time.sleep(0.1)
    led.value(0)
    time.sleep(0.9)
```

### ESP32 Code (Full Simulation)

```cpp
#include <HardwareSerial.h>

#define BUTTON_PIN 9
HardwareSerial picoSerial(1);

char wifiSSID[64] = "";
char wifiPassword[64] = "";
char statusMsg[128] = "Waiting...";

void setup() {
  Serial.begin(115200);
  picoSerial.begin(115200, SERIAL_8N1, 5, 4);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  
  Serial.println("[ESP32-C6] AI Agent Portable v2.0 Sim");
  Serial.println("[ESP32-C6] Waiting for Pico setup...");
}

void loop() {
  // Handle button
  if (digitalRead(BUTTON_PIN) == LOW) {
    Serial.println("\n[🎤] BUTTON PRESSED - Simulating voice query...");
    Serial.println("[🎤] Recording audio... (simulated)");
    delay(500);
    Serial.println("[📡] Sending to Wit.ai STT... (simulated)");
    delay(500);
    Serial.println("[🤖] Query: 'What is machine learning?'");
    Serial.println("[🤖] Xiaomi MiMo response: 'Machine learning is a type of AI that enables computers to learn from data without being explicitly programmed. It uses algorithms to identify patterns and make predictions or decisions based on those patterns.'");
    Serial.println("[📟] Response displayed on LCD!\n");
    delay(200);
  }
  
  // Handle Pico messages
  while (picoSerial.available() > 0) {
    String msg = picoSerial.readStringUntil('\n');
    msg.trim();
    if (msg.length() == 0) continue;
    
    Serial.print("[ESP32 RX] ");
    Serial.println(msg);
    
    if (msg.startsWith("WIFI|")) {
      Serial.println("[ESP32] Wi-Fi credentials received! Connecting...");
      Serial.println("[ESP32] ✓ Wi-Fi Connected! (simulated)");
    }
    else if (msg.startsWith("APIKEY|")) {
      Serial.println("[ESP32] API key received! Ready for AI queries.");
    }
    else if (msg.startsWith("STATUS|")) {
      Serial.println("[ESP32] Status update: System Ready!");
    }
  }
  
  delay(10);
}
```

### Expected Output

When you run this simulation and **click the button**, you'll see the full flow:

```
[ESP32-C6] AI Agent Portable v2.0 Sim
[ESP32-C6] Waiting for Pico setup...
[ESP32 RX] READY:ESP32-C6-Voice-v2.0
[ESP32 RX] WIFI|MyHomeWiFi|my_password_123
[ESP32] Wi-Fi credentials received! Connecting...
[ESP32] ✓ Wi-Fi Connected! (simulated)
[ESP32 RX] APIKEY|sk-or-v1-demo-key-12345
[ESP32] API key received! Ready for AI queries.
[ESP32 RX] STATUS|Telegram Bot Active|Bot:123456
[ESP32] Status update: System Ready!

[🎤] BUTTON PRESSED - Simulating voice query...
[🎤] Recording audio... (simulated)
[📡] Sending to Wit.ai STT... (simulated)
[🤖] Query: 'What is machine learning?'
[🤖] Xiaomi MiMo response: 'Machine learning is a type of AI...'
[📟] Response displayed on LCD!
```

---

## Part 6: Saving Your Wokwi Projects

### Without Account (Temporary)
- The project URL is auto-generated
- **Copy the URL** to save it
- Example: `https://wokwi.com/projects/123456789012345678`

### With Free Account (Recommended)
1. Click **"Sign In"** → create account with Google/GitHub/email
2. Your projects are saved automatically
3. You can create **unlimited projects**
4. Share projects by copying the URL [^114^]

---

## Part 7: Wokwi Limitations for This Project

| Feature | Wokwi Support | Workaround |
|---------|---------------|------------|
| **RP2350** | Not directly — use RP2040 Pico | Code is identical, just slower simulation [^110^] |
| **USB HID Keyboard** | ❌ Not supported | Can't simulate HID typing — test on real hardware |
| **Wi-Fi / HTTP** | ❌ No internet access | Use mock data / print statements instead [^111^] |
| **ESP32-C6 LCD (ST7789)** | ✅ Supported | Use Adafruit_ST7789 library [^112^] |
| **INMP441 I2S Mic** | ❌ Not available | Use button as trigger instead |
| **UART between boards** | ✅ Fully supported | Primary testing method |
| **Push button** | ✅ Fully supported | Click with mouse to test |
| **LEDs** | ✅ Fully supported | Visual feedback |
| **Serial Monitor** | ✅ Fully supported | Debug output |

### What You CAN Test in Wokwi

✅ UART communication between Pico and ESP32  
✅ Button input and debouncing  
✅ LED blinking and status indicators  
✅ Code logic and state machines  
✅ String parsing and message formats  
✅ Timing and delays  

### What You CANNOT Test in Wokwi

❌ USB HID keyboard automation (Pico typing on PC)  
❌ Wi-Fi connection and HTTP API calls  
❌ Actual speech-to-text transcription  
❌ Telegram bot integration  
❌ Real LCD display output (can simulate basic ST7789)  

---

## Part 8: Exporting to Real Hardware

Once your Wokwi simulation works:

1. **Copy the Pico code** from Wokwi's `main.py` → paste into your `CIRCUITPY/code.py`
2. **Copy the ESP32 code** from Wokwi → paste into Arduino IDE
3. **Wire exactly as shown** in the Wokwi diagram (same pins!)
4. **The UART connections are identical** — what works in Wokwi works in real life

---

## Quick Reference: Wokwi Project Links

| Project | What It Tests | Direct Link |
|---------|--------------|-------------|
| LED Blink | Basic Pico setup | [wokwi.com/projects/new/micropython-pi-pico](https://wokwi.com/projects/new/micropython-pi-pico) [^110^] |
| UART Test | Pico ↔ ESP32 communication | Create from scratch (guide above) |
| Button Test | Push-to-talk trigger | Add to UART project |
| Full Simulation | Complete message flow | Use code from Part 5 |

---

## Wokwi vs Real Hardware: Testing Strategy

| Phase | Where to Test | What to Verify |
|-------|--------------|----------------|
| **1. UART Communication** | Wokwi + Real | Message format, baud rate, pin connections |
| **2. Button Logic** | Wokwi + Real | Debounce, state transitions |
| **3. HID Keyboard** | Real hardware only | Terminal opening, command typing |
| **4. Wi-Fi + API** | Real hardware only | Network connection, HTTP requests |
| **5. Full Integration** | Real hardware only | End-to-end flow |

**Recommendation:** Spend 30 minutes in Wokwi testing Projects 1-3, then move to real hardware for the full experience.
