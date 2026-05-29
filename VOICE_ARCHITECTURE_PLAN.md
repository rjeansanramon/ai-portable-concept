# Voice Communication Architecture Plan

This document outlines the complete voice integration plan for the AI Agent Portable project, covering both the **immediate implementation** (ESP32-C6 + INMP441 microphone) and the **advanced roadmap** (full voice pipeline with Hermes Agent voice mode).

---

## 1. Overview: Voice Architecture

The voice system uses a **hybrid edge-cloud architecture**. The ESP32-C6 captures audio locally via the INMP441 I2S microphone, then sends it to a cloud Speech-to-Text (STT) service. The resulting text is then sent to the AI (Xiaomi MiMo via **direct API** at api.xiaomimimo.com/v1) and the response is displayed on the LCD. [^90^][^125^]

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         VOICE COMMAND PIPELINE                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐    I2S    ┌─────────────┐    HTTPS     ┌─────────────┐  │
│  │  INMP441     │ ────────> │  ESP32-C6   │ ───────────> │  Wit.ai /   │  │
│  │  MEMS Mic    │  16kHz    │  (Recording &│   Raw PCM    │  Whisper    │  │
│  │  24-bit PCM  │  16-bit   │   Streaming) │   Audio      │  STT API    │  │
│  └──────────────┘           └─────────────┘              └─────────────┘  │
│         ↑                                                       │          │
│         │  Push Button                                          ↓ Text     │
│         │  (GPIO9)                                    ┌─────────────────┐   │
│         │                                             │  Xiaomi MiMo    │   │
│         │                                             │  via Direct API │   │
│         │                                             └─────────────────┘   │
│         │                                                       │          │
│         │                                              ┌────────▼──────┐   │
│         │                                              │  ESP32-C6     │   │
│         └────────────── (New voice query) ─────────────│  LCD Display  │   │
│                                                        └───────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Hardware: INMP441 MEMS Microphone Module

Your INMP441 is an excellent choice for this project. It is a **low-power, high-performance MEMS microphone** with a digital I2S output, which means no analog-to-digital converter (ADC) is needed — the ESP32 reads the audio data directly via the I2S peripheral. [^90^][^94^]

### INMP441 Specifications

| Parameter | Value |
|-----------|-------|
| **Interface** | I2S (digital) |
| **Supply Voltage** | 1.8V – 3.3V |
| **Current Consumption** | ~1.4 mA (active), ~24 µA (sleep) |
| **Frequency Response** | 60 Hz – 15 kHz |
| **Bit Depth** | 24-bit I2S PCM |
| **SNR** | 61 dBA |
| **Dimensions** | Ø14 mm × 3.5 mm (with pin header) |
| **Weight** | ~0.7 g |
| **Price** | ₱198 (~$3.50) [^YourImage3^] |

### Wiring: ESP32-C6 → INMP441

| INMP441 Pin | ESP32-C6 Pin | Function |
|-------------|--------------|----------|
| **WS** (Word Select) | GPIO1 | I2S LRCLK — Left/Right channel select |
| **SCK** (Serial Clock) | GPIO2 | I2S BCLK — Bit clock |
| **SD** (Serial Data) | GPIO3 | I2S DIN — Audio data input to ESP32 |
| **3V3** | 3V3 | Power supply (3.3V) |
| **GND** | GND | Ground |
| **L/R** | GND | Channel select — **GND = Left channel**, 3V3 = Right channel |

**Note on I2S Pins:** The ESP32-C6 has a flexible GPIO matrix, meaning most pins can be assigned to I2S functions. The pins above (GPIO1, GPIO2, GPIO3) are chosen because they are free and close to the ESP32-C6's I2S peripheral. [^94^]

### Wiring Diagram

![Voice Wiring](voice_wiring_diagram.png)

---

## 3. Software Architecture

### 3.1 Audio Capture (ESP32-C6)

The ESP32-C6's I2S peripheral is configured to read audio from the INMP441 at **16 kHz, 16-bit, mono**. This is the optimal format for most Speech-to-Text APIs including Wit.ai, Whisper, and Google Speech Recognition. [^90^][^87^]

#### I2S Configuration

```cpp
i2s_config_t i2s_config = {
  .mode = I2S_MODE_MASTER | I2S_MODE_RX,      // Master, Receive only
  .sample_rate = 16000,                        // 16 kHz (Whisper native)
  .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
  .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT, // Mono, left channel
  .communication_format = I2S_COMM_FORMAT_STAND_I2S,
  .dma_buf_count = 8,
  .dma_buf_len = 1024
};
```

#### Recording Flow

| Step | Action | Detail |
|------|--------|--------|
| 1 | **User holds button** | GPIO9 reads LOW (pull-up, active LOW) |
| 2 | **I2S starts** | `i2s_start()` begins DMA audio capture |
| 3 | **Audio buffered** | Raw 16-bit PCM accumulated in PSRAM buffer |
| 4 | **User releases button** | `i2s_stop()` halts capture |
| 5 | **Audio sent to STT API** | HTTPS POST to Wit.ai or Whisper |
| 6 | **Text received** | Parsed from JSON response |
| 7 | **Text sent to AI** | Query Xiaomi MiMo via direct API |

### 3.2 Speech-to-Text Options

There are three viable STT providers for this project. Each has different trade-offs:

| Provider | Cost | Speed | Accuracy | Privacy | Setup Complexity |
|----------|------|-------|----------|---------|------------------|
| **Wit.ai (Meta)** | **Free** | 1-3s | Good | ❌ Cloud | Low — just a token [^90^] |
| **Groq Whisper** | **Free tier** | <1s | Very Good | ❌ Cloud | Low — API key only [^87^] |
| **OpenAI Whisper** | $0.006/min | 1-3s | Excellent | ❌ Cloud | Low — API key only [^87^] |
| **Local Whisper** | Free | 2-5s | Good | ✅ Local | High — needs host PC [^87^][^88^] |

#### Recommended: Wit.ai (Primary) + Groq (Fallback)

**Wit.ai** is the best starting point because it is completely free, requires no rate-limit concerns for personal use, and handles the raw PCM audio format natively. [^90^] The ESP32 sends audio with this content type:

```
Content-Type: audio/raw;encoding=signed-integer;bits=16;rate=16000;endian=little
```

**Groq Whisper** serves as an excellent fallback — it is blazingly fast (under 1 second) thanks to Groq's LPU inference engine, and the free tier is generous enough for personal use. [^87^]

#### Wit.ai Setup

1. Go to [wit.ai](https://wit.ai/) and log in with your Facebook/Meta account
2. Create a new app (e.g., "AI-Agent-Voice")
3. Go to **Settings** → copy the **Server Access Token**
4. Paste the token into the ESP32 code: `#define WIT_AI_TOKEN "your_token"`

### 3.3 Audio Buffering & Memory Management

The ESP32-C6 has **320KB SRAM** and supports **PSRAM** on some variants. For voice recording, audio buffering requires careful memory management:

| Recording Duration | Memory Required (16kHz, 16-bit, mono) |
|-------------------|--------------------------------------|
| 5 seconds | 160 KB |
| 10 seconds | 320 KB |
| 15 seconds | 480 KB |

**Strategy:** Allocate a **10-second buffer (320 KB)** using `ps_malloc()` (PSRAM). If PSRAM is not available on your ESP32-C6 variant, reduce the maximum recording to **5 seconds (160 KB)** which fits comfortably in SRAM.

```cpp
// Buffer allocation
maxAudioBytes = AUDIO_SAMPLE_RATE * AUDIO_BITS / 8 * MAX_RECORDING_SECONDS;
rawAudioData = (uint8_t*)ps_malloc(maxAudioBytes);  // Use PSRAM if available
```

---

## 4. Integration with Existing System

### 4.1 New State Machine States

The voice feature adds three new states to the ESP32's state machine:

| State | LED Color | Display | Description |
|-------|-----------|---------|-------------|
| **STATE_LISTENING** | Blinking **Red** | "🎤 RECORDING ████░░░░" + timer | Recording audio from INMP441 |
| **STATE_TRANSCRIBING** | Blinking **Orange** | "Processing Speech..." | Sending audio to STT API |
| **STATE_API_CALL** | Blinking **Cyan** | "THINKING..." overlay | Querying MiMo via direct API |

### 4.2 User Interaction Flow

```
[Device is READY]
      │
      ▼  [User holds push button]
[STATE_LISTENING] ── 🎤 ── [Audio visualizer on LCD]
      │
      ▼  [User releases button]
[STATE_TRANSCRIBING] ── 📡 ── [Sending to Wit.ai...]
      │
      ▼  [Text received from STT]
[STATE_API_CALL] ── 🤖 ── [Querying Xiaomi MiMo...]
      │
      ▼  [Response received]
[STATE_READY] ── ✓ ── [Response displayed on LCD]
```

### 4.3 Push Button Wiring

A **momentary push button** connects between **GPIO9** and **GND**:

```
ESP32-C6 GPIO9 ──┬── [Push Button] ─── GND
                 │
         Internal Pull-Up (INPUT_PULLUP)
```

The button is configured with `INPUT_PULLUP`, so it reads **HIGH** when not pressed and **LOW** when pressed. [^96^]

---

## 5. Hermes Agent Voice Mode (Parallel Track)

While the ESP32-C6 handles voice input via its own microphone, **Hermes Agent on the host PC** also has a built-in voice mode that can run simultaneously. [^86^][^88^]

### 5.1 Hermes Voice Mode Features

| Feature | Description | Command |
|---------|-------------|---------|
| **Push-to-talk (CLI)** | Press `Ctrl+B` to record in terminal | `/voice on` [^88^] |
| **Auto silence detection** | Stops recording after 3s of silence | Configurable [^87^] |
| **Whisper STT** | Local, Groq, or OpenAI transcription | Configurable [^89^] |
| **TTS Response** | Spoken replies via Edge TTS (free) | `/voice tts` [^86^] |
| **Telegram voice** | Send voice messages to Telegram bot | Hold voice button in Telegram [^86^] |

### 5.2 Hermes Voice Configuration

When the Pico sets up Hermes, it automatically writes this voice configuration to `~/.hermes/config.yaml`:

```yaml
stt:
  enabled: true
  provider: "local"           # Options: local, groq, openai, mistral, xai
  local:
    model: "base"             # tiny, base, small, medium, large-v3
  language: auto

voice:
  record_key: "ctrl+b"        # Key to start/stop recording
  max_recording_seconds: 120
  auto_tts: true              # Auto-enable text-to-speech
  beep_enabled: true          # Play record start/stop beeps
  silence_threshold: 200      # RMS level for silence detection
  silence_duration: 3.0       # Seconds of silence before auto-stop

tts:
  provider: "edge"            # Free! 322 voices, 74 languages
  edge:
    voice: "en-US-AriaNeural"
```

### 5.3 Voice Providers Comparison (Hermes)

| STT Provider | Model Size | Speed | Quality | Cost |
|-------------|-----------|-------|---------|------|
| **Local Whisper tiny** | ~75 MB | Fastest | Basic | Free [^89^] |
| **Local Whisper base** | ~150 MB | Fast | Good (default) | Free [^89^] |
| **Local Whisper small** | ~500 MB | Medium | Better | Free [^89^] |
| **Groq Whisper** | Cloud | <1s | Very Good | Free tier [^87^] |
| **OpenAI Whisper** | Cloud | 1-3s | Excellent | $0.006/min [^89^] |
| **Mistral Voxtral** | Cloud | <1s | Good | Requires key [^89^] |

The Pico automation installs all necessary voice dependencies:

```bash
# Faster Whisper (local STT)
.\venv\Scripts\python.exe -m pip install faster-whisper

# Audio recording
.\venv\Scripts\python.exe -m pip install sounddevice numpy
```

### 5.4 Using Voice in Telegram

Once the Hermes Telegram gateway is running, you can send **voice messages** directly to your bot. Hermes will:

1. Download the voice message from Telegram's servers
2. Transcribe it using the configured STT provider
3. Process the text through Xiaomi MiMo
4. Send the text response back to Telegram (and speak it if TTS is enabled) [^86^]

---

## 6. Implementation Roadmap

### Phase 1: Basic Voice (Immediate — INMP441 + Wit.ai)

| Task | Description | File |
|------|-------------|------|
| 1 | Wire INMP441 to ESP32-C6 (I2S + 3V3 + GND) | Hardware |
| 2 | Add push button to GPIO9 | Hardware |
| 3 | Flash `ai_agent_voice_display.ino` | Software |
| 4 | Create Wit.ai app and copy token | Configuration |
| 5 | Test: Hold button → speak → release → see text → see AI response | Integration |

**Expected outcome:** Press and hold the button, speak a question like "What is machine learning?", release the button, and see the AI response on the LCD within 5-8 seconds.

### Phase 2: Enhanced Voice (Week 2-3)

| Task | Description |
|------|-------------|
| 6 | Add audio level visualizer on LCD during recording |
| 7 | Implement Groq Whisper as STT fallback |
| 8 | Add wake-word detection ("Hey AI") using Edge Impulse [^96^] |
| 9 | Add speaker output via MAX98357A I2S DAC for TTS playback |
| 10 | Optimize buffer management for longer recordings (15s) |

### Phase 3: Full Voice Ecosystem (Month 2)

| Task | Description |
|------|-------------|
| 11 | Integrate voice queries with Hermes Agent on host PC |
| 12 | Two-way voice: ESP32 captures → sends text to Hermes → Hermes responds → ESP32 displays + speaks |
| 13 | Voice conversation history stored in Hermes memory |
| 14 | Multi-language support (Whisper supports 99 languages) [^86^] |

---

## 7. Alternative: ESP32-S3 Upgrade Path

The ESP32-C6 is capable for basic voice capture + STT API calls, but for more advanced voice processing, an **ESP32-S3** upgrade offers significant advantages: [^93^]

| Feature | ESP32-C6 | ESP32-S3 |
|---------|----------|----------|
| **CPU** | Single-core RISC-V 160MHz | Dual-core Xtensa LX7 240MHz |
| **AI Acceleration** | None | **Vector instructions (AI-ML)** |
| **RAM** | 320KB SRAM | 512KB SRAM + 8MB PSRAM |
| **Wake-word detection** | Cloud only | **Local (Audio Front End)** [^93^] |
| **Local Whisper** | Not feasible | **Tiny model possible** |
| **I2S** | Supported | Supported |
| **Price** | ₱1,094 | ₱1,200–1,500 |

**Recommendation:** Start with the ESP32-C6 + cloud STT. If you want **offline wake-word detection** or **local STT** later, upgrade to ESP32-S3.

---

## 8. Cost Summary (Voice Add-on)

| Component | Price (PHP) | Price (USD) |
|-----------|-------------|-------------|
| INMP441 MEMS Microphone | ₱198 | ~$3.50 |
| Push Button (tactile) | ~₱10 | ~$0.20 |
| Jumper wires (extra) | ~₱30 | ~$0.50 |
| **Voice add-on total** | **~₱238** | **~$4.20** |

**Full system cost (base + voice):** ~₱1,600 (~$28)

---

## 9. Troubleshooting Voice Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| No audio captured | Wrong I2S pin mapping | Verify WS/SCK/SD connections match code [^94^] |
| Garbled/static audio | L/R channel mismatch | Connect L/R pin to GND (left channel) [^90^] |
| Wit.ai returns no text | Audio format incorrect | Verify 16kHz, 16-bit, little-endian PCM [^90^] |
| "Connection failed" to Wit.ai | Wi-Fi not connected | Check Wi-Fi credentials |
| Slow transcription | Large audio file | Reduce max recording to 5 seconds |
| Button not responding | Wrong pull configuration | Use `INPUT_PULLUP`, button connects to GND [^96^] |
| Out of memory | Buffer too large | Reduce `MAX_RECORDING_SECONDS` or use PSRAM |

---

## 10. References

| Source | Topic |
|--------|-------|
| [Wit.ai Documentation](https://wit.ai/docs) [^90^] | Speech-to-Text API for ESP32 |
| [ESP32 I2S Audio](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/peripherals/i2s.html) [^94^] | I2S peripheral configuration |
| [Hermes Voice Mode](https://hermes-agent.nousresearch.com/docs/user-guide/features/voice-mode) [^88^] | Built-in voice features |
| [Hermes TTS/STT Config](https://hermes-agent.nousresearch.com/docs/user-guide/features/tts) [^89^] | Voice provider configuration |
| [Whisper Integration Blog](https://ctrlman.dev/blog/hermes-whisper-integration/) [^87^] | Custom Whisper setup in Hermes |
| [Edge Impulse Voice](https://www.hackster.io/ElectroScopeArchive/offline-esp32-voice-recognition-with-edge-impulse-fc93c9) [^96^] | Offline wake-word detection |
| [ESP32 AI Voice Assistant Paper](https://ijcrt.org/download1.php?file=IJCRT2604463.pdf) [^93^] | Academic reference for architecture |
