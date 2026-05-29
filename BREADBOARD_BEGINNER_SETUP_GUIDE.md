# Breadboard Setup Guide for Complete Beginners

**You don't need to know anything about electronics to follow this guide.** Every step is explained as if you've never touched a circuit board before. By the end, you'll have a fully working AI Agent Portable device — no soldering required.

---

## What You Need (Shopping List)

Before starting, make sure you have all these items on your desk:

| # | Item | What It Looks Like | Why You Need It | Price (₱) |
|---|------|-------------------|-----------------|-----------|
| 1 | **RP2350 16MB USB Dongle** | Small black PCB with USB-A plug on top | The "brain" — acts as a USB keyboard | ₱219 |
| 2 | **ESP32-C6 LCD Board** | Black PCB with a screen, labeled "Waveshare" | The display — shows AI responses | ₱1,094 |
| 3 | **INMP441 Microphone** | Small round black disc with metal pins | The ears — listens to your voice | ₱198 |
| 4 | **Push Button** | Small square button with 4 metal legs | The trigger — hold to talk | ~₱10 |
| 5 | **Breadboard** | White plastic board with lots of holes | The base — holds everything together | ~₱50 |
| 6 | **Jumper Wires (Male-to-Female)** | Colorful wires with metal pins on ends | The connections — plug between components | ~₱50 |
| 7 | **USB Cable** | Cable with USB-A and micro-USB ends | Powers the RP2350 | Included |
| | | **TOTAL** | | **~₱1,621** |

---

## Step 0: Understanding Your Breadboard (5 Minutes)

![Breadboard Basics](breadboard_basics.png)

A breadboard is like a **LEGO baseplate for electronics**. You push components into the holes, and metal strips inside connect them together. **No soldering needed** — just push and pull.

### The Three Zones of a Breadboard

| Zone | Color | What It Does | How to Use It |
|------|-------|--------------|---------------|
| **Top Power Rail (+)** | Red stripe | All holes in this row are **connected together** | Connect 3.3V power here |
| **Bottom Power Rail (-)** | Blue stripe | All holes in this row are **connected together** | Connect ground (GND) here |
| **Main Area (Middle)** | No stripe | Columns (a-e and f-j) are connected **vertically** (5 holes) | Place components and wires here |

### The Most Important Rule

> **The gap in the middle breaks the connection.** Columns a-e on the left are NOT connected to columns f-j on the right. Think of it as two separate buildings.

### Simple Analogy

Imagine the breadboard is an apartment building:
- **Power rails** = Hallways that run the full length of each floor
- **Main area columns** = Elevator shafts that connect 5 floors vertically
- **The gap** = A wall between two separate towers — no connection between them

---

## Step 1: Place the Breadboard (1 Minute)

1. Take your breadboard out of the package
2. Place it on your desk with the **red (+) stripe at the top** and **blue (-) stripe at the bottom**
3. The **numbers 1-30** should be on the left side, running top to bottom
4. Leave space around it — you'll add components on all sides

---

## Step 2: Place the ESP32-C6 LCD Board (2 Minutes)

The ESP32-C6 board is the largest component. It doesn't plug into the breadboard directly — it sits **next to** it, and you use wires to connect.

### Where to Put It

Place the ESP32-C6 board to the **right side** of your breadboard. The USB-C port should face **away from you** (toward the back of your desk).

### ESP32-C6 Pin Locations (What You Need to Know)

Look at the edge of the ESP32-C6 board. You'll see small labels next to each pin hole. Find these pins:

| Pin Label | Color in Diagram | What It Does |
|-----------|-----------------|--------------|
| **GPIO4** | Orange | UART TX — sends data TO the Pico |
| **GPIO5** | Orange | UART RX — receives data FROM the Pico |
| **GPIO1** | Purple | I2S WS — audio word select (for microphone) |
| **GPIO2** | Purple | I2S SCK — audio clock (for microphone) |
| **GPIO3** | Purple | I2S SD — audio data (for microphone) |
| **3V3** | Green | 3.3 Volt power input |
| **GND** | Red | Ground (0 volts) |

> **Don't worry about the other pins.** The LCD pins (GPIO6, 7, 14, 15, 21, 22) are already wired internally on the PCB — you don't connect them manually.

---

## Step 3: Place the INMP441 Microphone (2 Minutes)

The INMP441 is a small round disc with **6 metal pins** sticking out.

### How to Insert It

The INMP441 has **two rows of pins** on opposite sides. Push it into the breadboard so that:
- The **round side faces up** (the microphone hole should be visible)
- Each row of pins goes into a **different column** on the breadboard
- It's sitting in the **left area** of the breadboard (columns a-e)

### INMP441 Pin Labels (Looking from the Side)

Hold the INMP441 so the round top faces up. The pins on one side are:

```
        [Round top - microphone hole]
               │
    ┌──────────┴──────────┐
    │  3V3    GND    L/R  │   ← This row (3 pins)
    │                     │
    │  WS     SCK     SD  │   ← This row (3 pins)
    └─────────────────────┘
```

| Pin | Connects To | Wire Color |
|-----|------------|-----------|
| **3V3** | Breadboard top power rail (+) | Red |
| **GND** | Breadboard bottom power rail (-) | Black |
| **L/R** | Breadboard bottom power rail (-) | Black |
| **WS** | ESP32 GPIO1 | Purple |
| **SCK** | ESP32 GPIO2 | Purple |
| **SD** | ESP32 GPIO3 | Purple |

> **L/R = Left/Right channel.** Connect it to GND to select the left channel. You can ignore this pin's function — just wire it to ground.

---

## Step 4: Place the Push Button (1 Minute)

The push button is a small square with **4 metal legs**.

### How to Insert It

Push the button into the breadboard so that:
- It sits **across the gap** in the middle of the breadboard (this is important!)
- The button is in the **lower-right area** of the breadboard
- It should straddle the center divider — 2 legs on the left side (columns e/f), 2 legs on the right side (columns f/g)

### Why Across the Gap?

When the button is NOT pressed, the legs on the left are **not connected** to the legs on the right. When you press the button, they **become connected**. This is how the ESP32 detects the button press.

### Button Wiring

| Button Leg | Connects To | Wire Color |
|------------|------------|-----------|
| **Top-left** | ESP32 GPIO9 | Yellow |
| **Top-right** | Breadboard bottom power rail (-) | Black |
| **Bottom legs** | Nothing (they're connected internally) | — |

> **Only 2 of the 4 legs are used.** The button's internal wiring connects top-left to bottom-left, and top-right to bottom-right. Pressing the button connects the two pairs.

---

## Step 5: Connect the RP2350 (The Trickiest Part)

The RP2350 is a **USB dongle** — it plugs directly into your PC. But it also needs to connect to the breadboard for UART and power.

### Two Ways to Connect the RP2350

#### Option A: Using Male-to-Female Jumper Wires (Recommended)

This is the easiest method. You'll need **4 male-to-female jumper wires** (the kind with a pin on one end and a socket on the other).

| Female Socket (Goes on RP2350 pin) | Male Pin (Goes in breadboard) | Wire Color |
|-----------------------------------|------------------------------|-----------|
| **GP0** (look for label on RP2350) | Any hole in column f, row 25 | Orange |
| **GP1** | Any hole in column g, row 25 | Orange |
| **3V3** | Top power rail (+) | Red |
| **GND** | Bottom power rail (-) | Black |

Then from the breadboard, connect to the ESP32:
- Column f row 25 → ESP32 GPIO5 (with a regular male-to-male wire)
- Column g row 25 → ESP32 GPIO4 (with a regular male-to-male wire)

#### Option B: Using the Breadboard Directly (If Your Board Has Pins)

Some RP2350 USB dongles have **through-hole pins** on the bottom. If yours does:

1. Push the RP2350 into the breadboard so it **straddles the center gap**
2. The USB-A plug will stick out over the top edge of the breadboard
3. Connect wires from the breadboard holes to the ESP32

> **Most USB dongle RP2350 boards don't have breadboard-compatible pins.** Use Option A with male-to-female wires.

---

## Step 6: Wire Everything Together (The Main Event)

This is where you connect all the components with jumper wires. Follow the wire list **one at a time** — don't rush.

### Wire List (Do These in Order)

#### Power Connections (Do These First!)

| # | From | To | Wire Color | Why |
|---|------|-----|-----------|-----|
| 1 | RP2350 **3V3** pin | Breadboard **top (+) rail** | Red | Supplies 3.3V power |
| 2 | RP2350 **GND** pin | Breadboard **bottom (-) rail** | Black | Common ground |
| 3 | Breadboard **top (+) rail** | ESP32 **3V3** pin | Red | Powers ESP32 |
| 4 | Breadboard **bottom (-) rail** | ESP32 **GND** pin | Black | ESP32 ground |
| 5 | Breadboard **top (+) rail** | INMP441 **3V3** pin | Red | Powers microphone |
| 6 | Breadboard **bottom (-) rail** | INMP441 **GND** pin | Black | Mic ground |
| 7 | Breadboard **bottom (-) rail** | INMP441 **L/R** pin | Black | Left channel select |

#### UART Communication (Pico ↔ ESP32)

| # | From | To | Wire Color | Why |
|---|------|-----|-----------|-----|
| 8 | RP2350 **GP0** (TX) | ESP32 **GPIO5** (RX) | Orange | Data FROM Pico TO ESP32 |
| 9 | RP2350 **GP1** (RX) | ESP32 **GPIO4** (TX) | Orange | Data FROM ESP32 TO Pico |

> **Important:** TX connects to RX, and RX connects to TX. This is like a phone call — your mouth (TX) talks to their ear (RX).

#### I2S Audio (ESP32 ↔ Microphone)

| # | From | To | Wire Color | Why |
|---|------|-----|-----------|-----|
| 10 | ESP32 **GPIO1** | INMP441 **WS** | Purple | I2S Word Select signal |
| 11 | ESP32 **GPIO2** | INMP441 **SCK** | Purple | I2S Clock signal |
| 12 | ESP32 **GPIO3** | INMP441 **SD** | Purple | I2S Data signal |

#### Push Button

| # | From | To | Wire Color | Why |
|---|------|-----|-----------|-----|
| 13 | ESP32 **GPIO9** | Button **top-left leg** | Yellow | Detects button press |
| 14 | Breadboard **bottom (-) rail** | Button **top-right leg** | Black | Completes the circuit |

---

## Step 7: Verify Your Wiring (Critical!)

Before powering anything on, **double-check every connection** using this checklist:

### Power Check
- [ ] Red wire from RP2350 3V3 → top (+) rail
- [ ] Black wire from RP2350 GND → bottom (-) rail
- [ ] Red wire from top (+) rail → ESP32 3V3
- [ ] Black wire from bottom (-) rail → ESP32 GND
- [ ] Red wire from top (+) rail → INMP441 3V3
- [ ] Black wire from bottom (-) rail → INMP441 GND
- [ ] Black wire from bottom (-) rail → INMP441 L/R

### UART Check
- [ ] Orange wire from RP2350 GP0 → ESP32 GPIO5
- [ ] Orange wire from RP2350 GP1 → ESP32 GPIO4

### Audio Check
- [ ] Purple wire from ESP32 GPIO1 → INMP441 WS
- [ ] Purple wire from ESP32 GPIO2 → INMP441 SCK
- [ ] Purple wire from ESP32 GPIO3 → INMP441 SD

### Button Check
- [ ] Yellow wire from ESP32 GPIO9 → Button top-left
- [ ] Black wire from bottom (-) rail → Button top-right

---

## Step 8: Power On and Test (The Moment of Truth)

### Before You Plug In

1. **Verify all wires** using the checklist above
2. Make sure **no bare metal wires are touching each other** (could cause a short)
3. Have your Windows PC ready

### Plugging In

1. **Plug the RP2350 USB dongle into your Windows PC**
2. The RP2350 will power on and start executing the code
3. The ESP32-C6 will also power on (it's getting 3.3V from the RP2350)
4. The ESP32-C6 LCD should light up and show the boot screen

### What You Should See

| Time | What Happens | Where |
|------|-------------|-------|
| 0s | RP2350 LED blinks 3 times | On the RP2350 board |
| 2s | ESP32 LCD shows "AI AGENT PORTABLE v2.0" | On the LCD screen |
| 3s | Windows terminal opens automatically | On your PC screen |
| 5s | Commands start typing automatically | In the terminal window |
| 30s | Hermes Agent installs and launches | New window opens |
| 35s | LCD shows "Wi-Fi Connected!" | On the LCD screen |
| 40s | LCD shows "Ready - Hold button to talk!" | On the LCD screen |

### Testing the Button

1. **Hold the push button** for 2-3 seconds
2. Speak clearly: "What is artificial intelligence?"
3. **Release the button**
4. The LCD should show "Listening..." then "Transcribing..." then the AI response

### Testing Telegram

1. Open Telegram on your phone
2. Find your bot (the one you created with @BotFather)
3. Send a message: "Hello AI"
4. The bot should reply with an AI-generated response

---

## Troubleshooting (When Things Don't Work)

### Nothing Happens When I Plug In

| Symptom | Check | Fix |
|---------|-------|-----|
| No LED blink | Is the RP2350 plugged in firmly? | Push it in all the way |
| No LED blink | Is the 3V3 wire connected? | Check red wire to top (+) rail |
| LCD stays black | Is the ESP32 getting power? | Check red wire to ESP32 3V3 |
| LCD stays black | Is the ESP32 code flashed? | Re-flash the Arduino sketch |

### Terminal Doesn't Open

| Symptom | Check | Fix |
|---------|-------|-----|
| Nothing happens on PC | Is it a Windows PC? | This only works on Windows |
| Nothing happens on PC | Did you flash CircuitPython? | Re-flash the .uf2 file |
| Nothing happens on PC | Is `adafruit_hid` in the lib folder? | Copy the library |

### LCD Shows "Waiting for Wi-Fi" Forever

| Symptom | Check | Fix |
|---------|-------|-----|
| Wi-Fi not connecting | Are the UART wires correct? | Check GP0→GPIO5 and GP1→GPIO4 |
| Wi-Fi not connecting | Is the ESP32 code correct? | Re-flash with correct Wi-Fi credentials |

### Button Doesn't Work

| Symptom | Check | Fix |
|---------|-------|-----|
| No response | Is the button across the gap? | Move it to straddle the center divider |
| No response | Are the button wires correct? | GPIO9 → top-left, GND → top-right |

---

## Safety Tips (Important!)

| Rule | Why |
|------|-----|
| **Never connect 5V to the 3V3 pin** | Will damage the ESP32 and microphone |
| **Double-check before powering on** | Wrong wiring can damage components |
| **Unplug before rewiring** | Safer to change wires with no power |
| **Don't force components** | If it doesn't fit, check the orientation |
| **Keep drinks away** | Water + electronics = damage |

---

## Visual Reference

![Complete Assembly](breadboard_complete_assembly.png)

Refer to this diagram while wiring. Match the wire colors and component positions as closely as possible.

---

## Next Steps After It Works

1. **Test all three interfaces**: TUI, Telegram, and Voice Button
2. **Tweak the code**: Change the AI model, adjust settings
3. **Design an enclosure**: 3D print or use a project box
4. **Add a battery**: Make it truly portable with a power bank

---

## Glossary (Terms You Might Encounter)

| Term | Simple Explanation |
|------|-------------------|
| **UART** | A way for two chips to talk to each other using 2 wires (TX and RX) |
| **I2S** | A way to send digital audio between chips using 3 wires |
| **GPIO** | General Purpose Input/Output — a pin that can be used for anything |
| **3V3 / 3.3V** | The voltage level — like the "pressure" of electricity |
| **GND / Ground** | The return path for electricity — the "zero" reference point |
| **TX / RX** | Transmit and Receive — TX sends data, RX receives data |
| **Baudrate** | How fast data is sent — 115200 means 115,200 bits per second |
| **Pull-up resistor** | A built-in feature that keeps a pin at 3.3V unless pulled low |
| **Debounce** | A software technique to ignore electrical noise from button presses |
| **STT** | Speech-to-Text — converting your voice into written words |
| **TTS** | Text-to-Speech — converting written words into spoken voice |
