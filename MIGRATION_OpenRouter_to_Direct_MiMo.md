# Migration: OpenRouter → Direct Xiaomi MiMo API

You asked a great question. This document explains **why the change was made** and **what exactly changed** in all the code and documentation.

---

## Why Direct Xiaomi MiMo is Better Than OpenRouter

| Factor | OpenRouter (Old) | Xiaomi MiMo Direct (New) | Winner |
|--------|-----------------|-------------------------|--------|
| **Latency** | Extra hop: Hermes → OpenRouter → Xiaomi | Direct: Hermes → Xiaomi | **Direct** |
| **Cost** | OpenRouter markup on top of MiMo pricing | Native MiMo pricing only | **Direct** |
| **Reliability** | Third-party dependency | First-party API | **Direct** |
| **Features** | Limited to what OpenRouter exposes | Full MiMo API (TTS, audio, multimodal) | **Direct** |
| **Setup** | Need OpenRouter account + key | Just your MiMo console key | **Direct** |
| **Hermes Support** | Via `provider: openrouter` | Built-in `provider: xiaomi` [^120^][^121^] | **Direct** |

---

## What Changed in the Code

### 1. Pico Code (`code_v2_telegram_rp2350_mimo_direct.py`)

| Before (OpenRouter) | After (Direct MiMo) |
|--------------------|---------------------|
| `OPENROUTER_API_KEY = "sk-or-v1-..."` | `MIMO_API_KEY = "sk-..."` |
| `hermes config set provider openrouter` | `hermes config set provider xiaomi` |
| `hermes config set model xiaomi/mimo-v2-pro` | `hermes config set model mimo-v2.5-pro` |
| Sends `APIKEY|` (OpenRouter key) to ESP32 | Sends `APIKEY|` (MiMo key) + `MIMOCFG|model|url` |

### 2. ESP32 Code (`ai_agent_voice_display.ino`)

| Before (OpenRouter) | After (Direct MiMo) |
|--------------------|---------------------|
| URL: `https://openrouter.ai/api/v1/chat/completions` | URL: `https://api.xiaomimimo.com/v1/chat/completions` |
| Header: `Authorization: Bearer key` | Header: `api-key: sk-xxxxx` [^125^] |
| Model: `xiaomi/mimo-v2-pro` | Model: `mimo-v2.5-pro` [^126^] |
| Variable: `openRouterKey[128]` | Variable: `mimoApiKey[128]` |
| Extra headers: `HTTP-Referer`, `X-Title` | Removed (not needed for MiMo) |
| JSON field: `max_tokens` | JSON field: `max_completion_tokens` [^125^] |

### 3. Batch Script (`setup_ai_agent_mimo_direct.bat`)

| Before (OpenRouter) | After (Direct MiMo) |
|--------------------|---------------------|
| `hermes config set OPENROUTER_API_KEY ...` | `hermes config set MIMO_API_KEY ...` |
| `hermes config set provider openrouter` | `hermes config set provider xiaomi` |
| `hermes config set model xiaomi/mimo-v2-pro` | `hermes config set model mimo-v2.5-pro` |

---

## Xiaomi MiMo API Reference (Direct)

### Endpoint

```
POST https://api.xiaomimimo.com/v1/chat/completions
```

### Authentication Header

```
api-key: sk-YOUR-API-KEY-FROM-CONSOLE
```

> **Important:** Xiaomi uses `api-key` header, NOT `Authorization: Bearer`. This is different from OpenAI and OpenRouter. [^125^]

### Request Body (JSON)

```json
{
  "model": "mimo-v2.5-pro",
  "messages": [
    {
      "role": "system",
      "content": "You are MiMo, an AI assistant developed by Xiaomi."
    },
    {
      "role": "user",
      "content": "Explain neural networks in simple terms"
    }
  ],
  "max_completion_tokens": 1024,
  "temperature": 1.0,
  "top_p": 0.95
}
```

### Available Models [^126^]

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

---

## Hermes Configuration (Direct MiMo)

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

### Environment Variable

```bash
hermes config set MIMO_API_KEY sk-xxxxx
```

Hermes has a **built-in "xiaomi" provider** in its registry, so no custom endpoint configuration is needed. [^120^][^121^]

---

## Token Plan Users

If you're using Xiaomi MiMo's **Token Plan** (subscription), the base URL is different [^126^][^130^]:

| Region | Token Plan Base URL |
|--------|-------------------|
| China | `https://token-plan-cn.xiaomimimo.com/v1` |
| Singapore | `https://token-plan-sgp.xiaomimimo.com/v1` |
| Europe | `https://token-plan-ams.xiaomimimo.com/v1` |

Edit the Pico code:
```python
MIMO_BASE_URL = "https://token-plan-sgp.xiaomimimo.com/v1"  # Change for your region
MIMO_API_KEY = "tp-xxxxx"  # Token Plan keys start with "tp-"
```

---

## Files That Were Updated

| File | Change |
|------|--------|
| `pico_code/code_v2_telegram_rp2350_mimo_direct.py` | **NEW** — Full Pico code with direct MiMo |
| `esp32_code/ai_agent_voice_display/ai_agent_voice_display.ino` | Updated — Direct MiMo API calls |
| `pc_scripts/setup_ai_agent_mimo_direct.bat` | **NEW** — Windows batch with direct MiMo |
| `AI_AGENT_PORTABLE_BUILD_GUIDE.md` | Updated — All OpenRouter refs → MiMo direct |
| `VOICE_ARCHITECTURE_PLAN.md` | Updated — API references |
| `RP2350_16MB_SETUP_GUIDE.md` | Updated — Configuration section |
| `MIGRATION_OpenRouter_to_Direct_MiMo.md` | **NEW** — This document |

---

## What You Need to Do

1. **Get your MiMo API key** from [platform.xiaomimimo.com/console/api-keys](https://platform.xiaomimimo.com/console/api-keys)
2. **Edit the Pico code** — replace `MIMO_API_KEY` with your key
3. **Choose your model** — `mimo-v2.5-pro` is recommended
4. **Flash both boards** — same procedure as before
5. **Plug in and enjoy** — everything else works identically

No OpenRouter account needed. No extra fees. Direct access to Xiaomi MiMo.
