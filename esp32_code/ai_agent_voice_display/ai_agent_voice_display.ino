/*
  AI Agent Portable v2.1 - ESP32-C6 Voice Display Companion
  ============================================================
  Waveshare ESP32-C6 LCD 1.47" Display + INMP441 I2S Microphone
  
  Features:
    - Receives Wi-Fi credentials from Pico via UART
    - Connects to Wi-Fi network
    - INMP441 I2S microphone for voice commands
    - Push button to trigger voice recording
    - Sends audio to Wit.ai for speech-to-text
    - Displays AI Agent status and conversation on LCD
    - Queries DIRECT Xiaomi MiMo API (NOT via OpenRouter)
    - Telegram bot status indicator
    
  XIAOMI MIMO DIRECT API:
    Base URL:  https://api.xiaomimimo.com/v1
    Endpoint:  POST /v1/chat/completions
    Auth:      Header "api-key: sk-xxxxx"
    Models:    mimo-v2.5-pro | mimo-v2.5 | mimo-v2-flash
    Format:    OpenAI-compatible
    Docs:      https://platform.xiaomimimo.com/docs/en-US/
    
  Hardware: Waveshare ESP32-C6-LCD-1.47 + INMP441 Module
  Display: ST7789 172x320 IPS LCD
  Microphone: INMP441 MEMS I2S Omnidirectional
  
  UART Connection (from Pico):
    - GPIO4 = RX (receives from Pico GP0/TX)
    - GPIO5 = TX (sends to Pico GP1/RX)
    - 3V3 & GND

  I2S Connection (INMP441):
    - GPIO1 = WS  (Word Select / LRCLK)
    - GPIO2 = SCK (Serial Clock / BCLK)
    - GPIO3 = SD  (Serial Data / DIN)
    - 3V3 & GND
    - L/R pin -> GND (Left Channel)

  Push Button:
    - GPIO9 = Button (pulled up, connect to GND when pressed)

  LCD Pinout (onboard, fixed):
    - MOSI  -> GPIO6    - CS    -> GPIO14
    - SCLK  -> GPIO7    - DC    -> GPIO15
    - RST   -> GPIO21   - BL    -> GPIO22
    
  RGB LED -> GPIO8

  Author: AI Agent Portable Project
  Version: 2.1 (Direct Xiaomi MiMo - No OpenRouter)
*/

// ============================================================
// INCLUDES
// ============================================================
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <TFT_eSPI.h>
#include <FastLED.h>
#include <driver/i2s.h>  // ESP32 I2S driver

// ============================================================
// PIN DEFINITIONS
// ============================================================
// UART (for communication with Pico)
#define PICO_RX_PIN     4   // UART1 RX
#define PICO_TX_PIN     5   // UART1 TX

// I2S (INMP441 Microphone)
#define I2S_WS_PIN      1   // Word Select
#define I2S_SCK_PIN     2   // Serial Clock
#define I2S_SD_PIN      3   // Serial Data
#define I2S_PORT        I2S_NUM_0

// Push Button
#define BUTTON_PIN      9

// RGB LED
#define RGB_LED_PIN     8
#define NUM_LEDS        1

// Display backlight
#define TFT_BL_PIN      22

// ============================================================
// CONFIGURATION
// ============================================================
#define UART_BAUDRATE   115200
#define DISPLAY_WIDTH   172
#define DISPLAY_HEIGHT  320

// Audio settings for INMP441
#define AUDIO_SAMPLE_RATE     16000   // 16kHz for STT
#define AUDIO_BITS            16      // 16-bit PCM
#define AUDIO_CHANNELS        1       // Mono
#define AUDIO_BUFFER_SIZE     1024    // I2S buffer
#define MAX_RECORDING_SECONDS 10      // Max 10 seconds per recording
#define RECORDING_CHUNK_MS    100     // Process audio every 100ms

// API Configuration
char wifiSSID[64]     = "YOUR_WIFI_SSID";
char wifiPassword[64] = "YOUR_WIFI_PASSWORD";
char mimoApiKey[128]  = "sk-YOUR-MIMO-API-KEY";
char mimoModel[64]    = "mimo-v2.5-pro";
char mimoBaseUrl[128] = "https://api.xiaomimimo.com/v1";

// Wit.ai Configuration (for Speech-to-Text)
// Get token from: https://wit.ai/apps -> Create App -> Settings -> Server Access Token
#define WIT_AI_TOKEN      "YOUR_WIT_AI_SERVER_TOKEN"
#define WIT_AI_URL        "https://api.wit.ai/speech?v=20230215"

// Xiaomi MiMo DIRECT API (NOT OpenRouter!)
// Base URL and model are configurable via UART from Pico
// Auth header: "api-key: sk-xxxxx" (NOT "Authorization: Bearer")
#define MIMO_API_HOST       "api.xiaomimimo.com"
#define MIMO_API_PORT       443
#define MIMO_API_ENDPOINT   "/v1/chat/completions"

// Timing
#define WIFI_TIMEOUT_MS     20000
#define API_TIMEOUT_MS      30000
#define SCREEN_REFRESH_MS   100

// ============================================================
// GLOBALS
// ============================================================
TFT_eSPI tft = TFT_eSPI();
HardwareSerial picoSerial(1);
CRGB leds[NUM_LEDS];

// I2S audio buffer
int16_t audioBuffer[AUDIO_BUFFER_SIZE];
uint8_t* rawAudioData = nullptr;
size_t totalAudioBytes = 0;
size_t maxAudioBytes = 0;

// State machine
enum SystemState {
  STATE_BOOT,
  STATE_WAIT_WIFI_CREDENTIALS,
  STATE_CONNECTING_WIFI,
  STATE_WIFI_CONNECTED,
  STATE_READY,
  STATE_LISTENING,       // Recording audio
  STATE_TRANSCRIBING,    // Sending to STT API
  STATE_API_CALL,        // Calling MiMo AI
  STATE_ERROR
};

SystemState currentState = STATE_BOOT;
SystemState lastState = STATE_BOOT;

// Conversation
char lastUserMessage[256] = "";
char lastAIResponse[512] = "";
char statusMessage[128] = "Booting...";
char telegramStatus[64] = "";

// Timing
unsigned long lastScreenUpdate = 0;
unsigned long stateEntryTime = 0;
unsigned long bootTime = 0;
unsigned long recordingStartTime = 0;

// Wi-Fi
int wifiRetryCount = 0;
#define MAX_WIFI_RETRIES 3

// Button
bool buttonPressed = false;
bool lastButtonState = true;  // Pull-up, so HIGH = not pressed

// ============================================================
// SETUP
// ============================================================
void setup() {
  bootTime = millis();
  stateEntryTime = millis();
  
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n========================================");
  Serial.println("  AI AGENT PORTABLE v2.1");
  Serial.println("  ESP32-C6 Voice Display Companion");
  Serial.println("  DIRECT Xiaomi MiMo API (No OpenRouter)");
  Serial.println("========================================");
  
  // RGB LED
  FastLED.addLeds<WS2811, RGB_LED_PIN, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(50);
  leds[0] = CRGB::Blue;
  FastLED.show();
  
  // Initialize button
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  
  // Initialize UART
  picoSerial.begin(UART_BAUDRATE, SERIAL_8N1, PICO_RX_PIN, PICO_TX_PIN);
  Serial.println("[+] UART initialized");
  
  // Initialize I2S for INMP441
  initI2S();
  
  // Initialize display
  initDisplay();
  showBootScreen();
  
  // Send READY to Pico
  delay(500);
  picoSerial.println("READY:ESP32-C6-Voice-v2.1-MiMoDirect");
  Serial.println("[+] Sent READY to Pico");
  
  transitionTo(STATE_WAIT_WIFI_CREDENTIALS);
}

// ============================================================
// I2S INITIALIZATION
// ============================================================
void initI2S() {
  Serial.println("[*] Initializing I2S for INMP441...");
  
  i2s_config_t i2s_config = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
    .sample_rate = AUDIO_SAMPLE_RATE,
    .bits_per_sample = i2s_bits_per_sample_t(AUDIO_BITS),
    .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT,  // Mono, left channel
    .communication_format = I2S_COMM_FORMAT_STAND_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
    .dma_buf_count = 8,
    .dma_buf_len = AUDIO_BUFFER_SIZE,
    .use_apll = false,
    .tx_desc_auto_clear = false,
    .fixed_mclk = 0
  };
  
  i2s_pin_config_t pin_config = {
    .bck_io_num = I2S_SCK_PIN,
    .ws_io_num = I2S_WS_PIN,
    .data_out_num = I2S_PIN_NO_CHANGE,  // No output
    .data_in_num = I2S_SD_PIN
  };
  
  esp_err_t err = i2s_driver_install(I2S_PORT, &i2s_config, 0, NULL);
  if (err != ESP_OK) {
    Serial.printf("[!] I2S driver install failed: %d\n", err);
    return;
  }
  
  err = i2s_set_pin(I2S_PORT, &pin_config);
  if (err != ESP_OK) {
    Serial.printf("[!] I2S set pin failed: %d\n", err);
    return;
  }
  
  // Stop I2S initially (start only when recording)
  i2s_stop(I2S_PORT);
  
  // Allocate max recording buffer
  maxAudioBytes = AUDIO_SAMPLE_RATE * AUDIO_BITS / 8 * MAX_RECORDING_SECONDS;
  rawAudioData = (uint8_t*)ps_malloc(maxAudioBytes);
  if (!rawAudioData) {
    Serial.println("[!] Failed to allocate audio buffer");
  } else {
    Serial.printf("[+] I2S initialized, audio buffer: %d bytes\n", maxAudioBytes);
  }
}

void startRecording() {
  if (!rawAudioData) return;
  
  totalAudioBytes = 0;
  i2s_start(I2S_PORT);
  i2s_zero_dma_buffer(I2S_PORT);
  recordingStartTime = millis();
  
  Serial.println("[🎤] Recording started...");
  strcpy(statusMessage, "Listening...");
  transitionTo(STATE_LISTENING);
}

void stopRecording() {
  i2s_stop(I2S_PORT);
  
  Serial.printf("[🎤] Recording stopped. Captured %d bytes\n", totalAudioBytes);
  
  if (totalAudioBytes > 0) {
    strcpy(statusMessage, "Transcribing...");
    transitionTo(STATE_TRANSCRIBING);
    
    // Send to Wit.ai for transcription
    sendAudioToWitAI();
  } else {
    strcpy(statusMessage, "No audio captured");
    transitionTo(STATE_READY);
  }
}

void recordAudioChunk() {
  if (currentState != STATE_LISTENING) return;
  
  size_t bytesRead = 0;
  i2s_read(I2S_PORT, audioBuffer, sizeof(audioBuffer), &bytesRead, portMAX_DELAY);
  
  if (bytesRead > 0 && totalAudioBytes + bytesRead <= maxAudioBytes) {
    memcpy(rawAudioData + totalAudioBytes, audioBuffer, bytesRead);
    totalAudioBytes += bytesRead;
  }
  
  // Auto-stop after max duration or button release
  if (millis() - recordingStartTime > MAX_RECORDING_SECONDS * 1000) {
    stopRecording();
  }
}

// ============================================================
// SPEECH-TO-TEXT (Wit.ai)
// ============================================================
void sendAudioToWitAI() {
  Serial.println("[*] Sending audio to Wit.ai for transcription...");
  
  if (WiFi.status() != WL_CONNECTED) {
    strcpy(lastAIResponse, "Error: No Wi-Fi");
    transitionTo(STATE_READY);
    return;
  }
  
  WiFiClientSecure client;
  client.setInsecure();  // Skip cert verification
  
  if (!client.connect("api.wit.ai", 443)) {
    Serial.println("[!] Failed to connect to Wit.ai");
    strcpy(lastAIResponse, "STT connection failed");
    transitionTo(STATE_READY);
    return;
  }
  
  // Build HTTP headers
  String headers = String("POST /speech?v=20230215 HTTP/1.1\r\n") +
                   "Host: api.wit.ai\r\n" +
                   "Authorization: Bearer " + String(WIT_AI_TOKEN) + "\r\n" +
                   "Content-Type: audio/raw;encoding=signed-integer;bits=16;rate=16000;endian=little\r\n" +
                   "Content-Length: " + String(totalAudioBytes) + "\r\n" +
                   "Connection: close\r\n\r\n";
  
  client.print(headers);
  
  // Send raw audio data
  const size_t chunkSize = 512;
  size_t sent = 0;
  while (sent < totalAudioBytes) {
    size_t toSend = min(chunkSize, totalAudioBytes - sent);
    client.write(rawAudioData + sent, toSend);
    sent += toSend;
    delay(1);  // Small delay to prevent buffer overflow
  }
  
  Serial.println("[+] Audio sent, waiting for response...");
  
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
  
  Serial.println("[+] Wit.ai response received");
  
  // Parse response - extract "text" field
  parseWitResponse(response);
}

void parseWitResponse(String& response) {
  // Wit.ai returns JSON lines, we want the last "text" field
  String transcript = "";
  int lastTextIndex = response.lastIndexOf("\"text\": \"");
  
  if (lastTextIndex != -1) {
    int start = lastTextIndex + 9;
    int end = response.indexOf("\"", start);
    if (end != -1) {
      transcript = response.substring(start, end);
    }
  }
  
  if (transcript.length() > 0) {
    Serial.print("[+] Transcript: ");
    Serial.println(transcript);
    
    transcript.toCharArray(lastUserMessage, sizeof(lastUserMessage));
    
    // Now send to MiMo API
    callMiMoAPI(transcript);
  } else {
    Serial.println("[!] No speech detected");
    strcpy(lastAIResponse, "I didn't catch that. Try again.");
    transitionTo(STATE_READY);
  }
}

// Alternative: Use OpenAI Whisper API instead of Wit.ai
void sendAudioToWhisper() {
  // Similar to Wit.ai but uses OpenRouter's Whisper endpoint
  // Content-Type: multipart/form-data
  // This requires more complex HTTP multipart encoding
  // For now, Wit.ai is simpler and free
}

// ============================================================
// MAIN LOOP
// ============================================================
void loop() {
  // Handle button for voice recording
  handleButton();
  
  // Record audio if in listening state
  if (currentState == STATE_LISTENING) {
    recordAudioChunk();
  }
  
  // Check for messages from Pico via UART
  handlePicoCommunication();
  
  // Update state machine
  updateStateMachine();
  
  // Update display
  if (millis() - lastScreenUpdate > SCREEN_REFRESH_MS) {
    updateDisplay();
    lastScreenUpdate = millis();
  }
  
  // LED status
  updateLEDStatus();
  
  delay(10);
}

// ============================================================
// BUTTON HANDLER
// ============================================================
void handleButton() {
  bool currentState = digitalRead(BUTTON_PIN);
  
  // Button pressed (LOW, since pull-up)
  if (lastButtonState == HIGH && currentState == LOW) {
    delay(50);  // Debounce
    if (digitalRead(BUTTON_PIN) == LOW) {
      buttonPressed = true;
      
      if (::currentState == STATE_READY || ::currentState == STATE_WIFI_CONNECTED) {
        startRecording();
      }
    }
  }
  
  // Button released
  if (lastButtonState == LOW && currentState == HIGH) {
    delay(50);  // Debounce
    if (digitalRead(BUTTON_PIN) == HIGH) {
      buttonPressed = false;
      
      if (::currentState == STATE_LISTENING) {
        stopRecording();
      }
    }
  }
  
  lastButtonState = currentState;
}

// ============================================================
// DISPLAY FUNCTIONS (from v1.0 + voice additions)
// ============================================================
void initDisplay() {
  tft.init();
  tft.setRotation(0);
  tft.fillScreen(TFT_BLACK);
  pinMode(TFT_BL_PIN, OUTPUT);
  digitalWrite(TFT_BL_PIN, HIGH);
}

void showBootScreen() {
  tft.fillScreen(TFT_BLACK);
  tft.setTextColor(TFT_CYAN, TFT_BLACK);
  tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("AI AGENT", DISPLAY_WIDTH/2, 35, 2);
  tft.drawString("PORTABLE", DISPLAY_WIDTH/2, 60, 2);
  tft.setTextColor(TFT_MAGENTA, TFT_BLACK);
  tft.setTextSize(1);
  tft.drawString("v2.0 | Voice + Telegram", DISPLAY_WIDTH/2, 88, 1);
  tft.drawLine(10, 105, DISPLAY_WIDTH-10, 105, TFT_DARKGREY);
  tft.setTextColor(TFT_YELLOW, TFT_BLACK);
  tft.drawString("Initializing...", DISPLAY_WIDTH/2, 125, 1);
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  tft.setTextDatum(TL_DATUM);
  tft.drawString("LCD: 172x320 ST7789", 10, 165, 1);
  tft.drawString("Wi-Fi 6 | BLE 5", 10, 180, 1);
  tft.drawString("INMP441 I2S Mic", 10, 195, 1);
  tft.drawString("Waiting for Pico...", 10, 210, 1);
}

void updateDisplay() {
  if (currentState == lastState && currentState != STATE_LISTENING) return;
  lastState = currentState;
  
  switch (currentState) {
    case STATE_WAIT_WIFI_CREDENTIALS: renderWaitWiFiScreen(); break;
    case STATE_CONNECTING_WIFI: renderConnectingScreen(); break;
    case STATE_WIFI_CONNECTED:
    case STATE_READY: renderMainInterface(); break;
    case STATE_LISTENING: renderListeningScreen(); break;
    case STATE_TRANSCRIBING: renderTranscribingScreen(); break;
    case STATE_API_CALL: renderApiCallScreen(); break;
    case STATE_ERROR: renderErrorScreen(); break;
    default: break;
  }
}

void renderWaitWiFiScreen() {
  tft.fillScreen(TFT_BLACK);
  tft.setTextColor(TFT_CYAN, TFT_BLACK); tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM); tft.drawString("WAITING", DISPLAY_WIDTH/2, 30, 2);
  tft.setTextColor(TFT_WHITE, TFT_BLACK); tft.setTextSize(1);
  tft.drawString("for Wi-Fi credentials", DISPLAY_WIDTH/2, 55, 1);
  int dots = ((millis() - stateEntryTime) / 500) % 4;
  String d = ""; for(int i=0;i<dots;i++) d+=".";
  tft.setTextColor(TFT_YELLOW, TFT_BLACK);
  tft.drawString("From Pico" + d, DISPLAY_WIDTH/2, 80, 1);
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK); tft.setTextDatum(TL_DATUM);
  tft.drawString("UART: 115200", 10, 120, 1);
  tft.drawString("RX:GPIO4 TX:GPIO5", 10, 138, 1);
}

void renderConnectingScreen() {
  tft.fillScreen(TFT_BLACK);
  tft.setTextColor(TFT_YELLOW, TFT_BLACK); tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM); tft.drawString("CONNECTING", DISPLAY_WIDTH/2, 30, 2);
  tft.setTextColor(TFT_WHITE, TFT_BLACK); tft.setTextSize(1);
  tft.drawString(wifiSSID, DISPLAY_WIDTH/2, 58, 1);
  int barW = DISPLAY_WIDTH - 20;
  int prog = ((millis() - stateEntryTime) * barW) / WIFI_TIMEOUT_MS;
  if(prog > barW) prog = barW;
  tft.drawRect(10, 82, barW, 14, TFT_WHITE);
  if(prog > 0) tft.fillRect(12, 84, prog-4, 10, TFT_GREEN);
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  tft.drawString("Attempt " + String(wifiRetryCount) + "/" + String(MAX_WIFI_RETRIES), DISPLAY_WIDTH/2, 108, 1);
}

void renderMainInterface() {
  static bool first = true;
  if(first) { tft.fillScreen(TFT_BLACK); first=false; }
  
  // Header
  tft.fillRect(0, 0, DISPLAY_WIDTH, 38, TFT_DARKGREEN);
  tft.setTextColor(TFT_WHITE, TFT_DARKGREEN); tft.setTextSize(1);
  tft.setTextDatum(TL_DATUM);
  tft.drawString("AI Agent v2.0", 4, 4, 1);
  tft.setTextDatum(TR_DATUM);
  String sig = String(WiFi.RSSI()) + "dBm";
  tft.drawString(sig, DISPLAY_WIDTH-4, 4, 1);
  tft.setTextDatum(TL_DATUM);
  tft.setTextColor(TFT_YELLOW, TFT_DARKGREEN);
  tft.drawString(WiFi.localIP().toString(), 4, 20, 1);
  
  // Telegram status
  if(strlen(telegramStatus) > 0) {
    tft.setTextColor(TFT_CYAN, TFT_DARKGREEN);
    tft.drawString(telegramStatus, DISPLAY_WIDTH-4, 20, 1);
  }
  
  tft.drawLine(0, 39, DISPLAY_WIDTH, 39, TFT_GREY);
  
  // Status
  tft.fillRect(0, 40, DISPLAY_WIDTH, 22, TFT_BLACK);
  tft.setTextColor(TFT_CYAN, TFT_BLACK); tft.setTextDatum(TL_DATUM);
  tft.drawString(statusMessage, 4, 44, 1);
  
  // Conversation
  int cy = 72;
  tft.setTextColor(TFT_ORANGE, TFT_BLACK);
  tft.drawString("You:", 4, cy, 1);
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  drawWrappedText(lastUserMessage, 4, cy+14, DISPLAY_WIDTH-8, 11, 1);
  
  int ay = cy + 55;
  tft.drawLine(4, ay-6, DISPLAY_WIDTH-4, ay-6, TFT_DARKGREY);
  tft.setTextColor(TFT_GREEN, TFT_BLACK);
  tft.drawString("MiMo:", 4, ay, 1);
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  drawWrappedText(lastAIResponse, 4, ay+14, DISPLAY_WIDTH-8, 11, 1);
  
  // Voice hint
  tft.fillRect(0, DISPLAY_HEIGHT-38, DISPLAY_WIDTH, 38, TFT_DARKGREY);
  tft.setTextColor(TFT_BLACK, TFT_DARKGREY); tft.setTextDatum(MC_DATUM);
  tft.drawString("HOLD BUTTON to Talk", DISPLAY_WIDTH/2, DISPLAY_HEIGHT-26, 1);
  tft.setTextDatum(TR_DATUM);
  unsigned long up = (millis()-bootTime)/1000;
  tft.drawString(String(up/60)+"m "+String(up%60)+"s", DISPLAY_WIDTH-4, DISPLAY_HEIGHT-26, 1);
}

void renderListeningScreen() {
  // Animate listening indicator
  static int bars = 0;
  bars = ((millis() - stateEntryTime) / 150) % 8;
  
  tft.fillRect(0, DISPLAY_HEIGHT-38, DISPLAY_WIDTH, 38, TFT_RED);
  tft.setTextColor(TFT_WHITE, TFT_RED); tft.setTextDatum(MC_DATUM);
  
  String barStr = "";
  for(int i=0;i<bars+1;i++) barStr += "█";
  for(int i=bars+1;i<8;i++) barStr += "░";
  
  tft.drawString("🎤 RECORDING " + barStr, DISPLAY_WIDTH/2, DISPLAY_HEIGHT-26, 1);
  
  // Show recording time
  int recSec = (millis() - recordingStartTime) / 1000;
  tft.setTextColor(TFT_YELLOW, TFT_RED);
  tft.drawString(String(recSec) + "s / " + String(MAX_RECORDING_SECONDS) + "s", DISPLAY_WIDTH/2, DISPLAY_HEIGHT-10, 1);
  
  // Visualizer bars at top of screen area
  for(int i=0;i<10;i++) {
    int h = random(5, 35);
    int x = 10 + i * 15;
    tft.fillRect(x, 120-h/2, 10, h/2, TFT_MAGENTA);
    tft.fillRect(x, 120, 10, h/2, TFT_MAGENTA);
  }
}

void renderTranscribingScreen() {
  tft.fillRect(0, DISPLAY_HEIGHT-38, DISPLAY_WIDTH, 38, TFT_ORANGE);
  tft.setTextColor(TFT_BLACK, TFT_ORANGE); tft.setTextDatum(MC_DATUM);
  tft.drawString("Processing Speech...", DISPLAY_WIDTH/2, DISPLAY_HEIGHT-26, 1);
}

void renderApiCallScreen() {
  renderMainInterface();
  int cx = DISPLAY_WIDTH/2, cy = DISPLAY_HEIGHT/2;
  tft.fillRect(cx-40, cy-10, 80, 20, TFT_BLACK);
  tft.drawRect(cx-40, cy-10, 80, 20, TFT_ORANGE);
  tft.setTextColor(TFT_ORANGE, TFT_BLACK); tft.setTextDatum(MC_DATUM);
  tft.drawString("THINKING...", cx, cy, 1);
}

void renderErrorScreen() {
  tft.fillScreen(TFT_BLACK);
  tft.setTextColor(TFT_RED, TFT_BLACK); tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM); tft.drawString("ERROR", DISPLAY_WIDTH/2, 45, 2);
  tft.setTextColor(TFT_WHITE, TFT_BLACK); tft.setTextSize(1);
  tft.drawString(statusMessage, DISPLAY_WIDTH/2, 80, 1);
}

void drawWrappedText(const char* text, int x, int y, int maxW, int lh, int font) {
  if(!text || strlen(text)==0) return;
  String words = String(text);
  String line = "";
  int cy = y;
  for(int i=0;i<words.length() && cy < DISPLAY_HEIGHT-45;i++){
    String test = line + words.substring(i,i+1);
    if(tft.textWidth(test.c_str(), font) > maxW || words[i]=='\n'){
      tft.drawString(line, x, cy, font);
      cy += lh;
      line = words[i]=='\n'?"":String(words[i]);
    } else {
      line += words[i];
    }
  }
  if(line.length()>0 && cy < DISPLAY_HEIGHT-45) tft.drawString(line, x, cy, font);
}

// ============================================================
// STATE MACHINE
// ============================================================
void transitionTo(SystemState ns) {
  if(currentState == ns) return;
  currentState = ns;
  stateEntryTime = millis();
  lastState = (SystemState)-1;
  
  switch(ns) {
    case STATE_WAIT_WIFI_CREDENTIALS: strcpy(statusMessage, "Wait Wi-Fi..."); break;
    case STATE_CONNECTING_WIFI: strcpy(statusMessage, "Connecting..."); break;
    case STATE_WIFI_CONNECTED: strcpy(statusMessage, "Connected!"); break;
    case STATE_READY: strcpy(statusMessage, "Ready - Hold button to talk!"); break;
    case STATE_LISTENING: strcpy(statusMessage, "Listening..."); break;
    case STATE_TRANSCRIBING: strcpy(statusMessage, "Transcribing..."); break;
    case STATE_API_CALL: strcpy(statusMessage, "Talking to MiMo..."); break;
    case STATE_ERROR: break;
  }
}

void updateStateMachine() {
  switch(currentState) {
    case STATE_CONNECTING_WIFI: handleWiFiConnection(); break;
    default: break;
  }
}

void handleWiFiConnection() {
  if(WiFi.status() == WL_CONNECTED) {
    Serial.print("[+] Wi-Fi IP: "); Serial.println(WiFi.localIP());
    transitionTo(STATE_WIFI_CONNECTED);
    delay(500);
    transitionTo(STATE_READY);
    return;
  }
  if(millis() - stateEntryTime > WIFI_TIMEOUT_MS) {
    wifiRetryCount++;
    if(wifiRetryCount >= MAX_WIFI_RETRIES) {
      strcpy(statusMessage, "Wi-Fi failed");
      transitionTo(STATE_ERROR); return;
    }
    WiFi.disconnect(); delay(1000);
    WiFi.begin(wifiSSID, wifiPassword);
    stateEntryTime = millis();
  }
}

void startWiFiConnection() {
  Serial.print("[*] Connecting to: "); Serial.println(wifiSSID);
  WiFi.mode(WIFI_STA); WiFi.disconnect(); delay(100);
  WiFi.begin(wifiSSID, wifiPassword);
  transitionTo(STATE_CONNECTING_WIFI);
}

// ============================================================
// PICO COMMUNICATION
// ============================================================
void handlePicoCommunication() {
  while(picoSerial.available() > 0) {
    String msg = picoSerial.readStringUntil('\n');
    msg.trim();
    if(msg.length() == 0) continue;
    Serial.print("[PICO->ESP32] "); Serial.println(msg);
    processPicoMessage(msg);
  }
}

void processPicoMessage(String& msg) {
  if(msg.startsWith("WIFI|")) {
    int s1 = msg.indexOf('|');
    int s2 = msg.indexOf('|', s1+1);
    if(s1>0 && s2>s1) {
      msg.substring(s1+1, s2).toCharArray(wifiSSID, sizeof(wifiSSID));
      msg.substring(s2+1).toCharArray(wifiPassword, sizeof(wifiPassword));
      startWiFiConnection();
    }
  }
  else if(msg.startsWith("APIKEY|")) {
    // Xiaomi MiMo API key (format: sk-xxxxx)
    int s = msg.indexOf('|');
    if(s>0) {
      msg.substring(s+1).toCharArray(mimoApiKey, sizeof(mimoApiKey));
      Serial.print("[+] MiMo API key received (first 10 chars): ");
      Serial.println(String(mimoApiKey).substring(0, 10) + "...");
    }
  }
  else if(msg.startsWith("MIMOCFG|")) {
    // MiMo model and base URL config: MIMOCFG|model|base_url
    int s1 = msg.indexOf('|');
    int s2 = msg.indexOf('|', s1+1);
    if(s1>0 && s2>s1) {
      msg.substring(s1+1, s2).toCharArray(mimoModel, sizeof(mimoModel));
      msg.substring(s2+1).toCharArray(mimoBaseUrl, sizeof(mimoBaseUrl));
      Serial.print("[+] MiMo model set: "); Serial.println(mimoModel);
      Serial.print("[+] MiMo base URL set: "); Serial.println(mimoBaseUrl);
    }
  }
  else if(msg.startsWith("STATUS|")) {
    int s1 = msg.indexOf('|');
    int s2 = msg.indexOf('|', s1+1);
    if(s1>0 && s2>s1) {
      msg.substring(s1+1, s2).toCharArray(statusMessage, sizeof(statusMessage));
      msg.substring(s2+1).toCharArray(telegramStatus, sizeof(telegramStatus));
    }
  }
  else if(msg.startsWith("QUERY|")) {
    int s = msg.indexOf('|');
    if(s>0) {
      String q = msg.substring(s+1);
      q.toCharArray(lastUserMessage, sizeof(lastUserMessage));
      callMiMoAPI(q);
    }
  }
}

// ============================================================
// XIAOMI MIMO API (via OpenRouter)
// ============================================================
void callMiMoAPI(String& userMsg) {
  if(WiFi.status() != WL_CONNECTED) {
    strcpy(lastAIResponse, "Error: No Wi-Fi");
    transitionTo(STATE_READY); return;
  }
  if(strlen(mimoApiKey) < 10) {
    strcpy(lastAIResponse, "Error: No MiMo API key");
    transitionTo(STATE_READY); return;
  }
  
  transitionTo(STATE_API_CALL);
  Serial.println("[*] Calling Xiaomi MiMo DIRECT API...");
  Serial.print("[*] Model: "); Serial.println(mimoModel);
  Serial.print("[*] Base URL: "); Serial.println(mimoBaseUrl);
  
  HTTPClient http;
  http.setTimeout(API_TIMEOUT_MS);
  
  // Build full URL from base URL + endpoint
  String fullUrl = String(mimoBaseUrl) + "/chat/completions";
  http.begin(fullUrl);
  
  // Xiaomi MiMo uses "api-key" header (NOT "Authorization: Bearer")
  http.addHeader("Content-Type", "application/json");
  http.addHeader("api-key", String(mimoApiKey));
  
  StaticJsonDocument<1024> doc;
  doc["model"] = mimoModel;
  doc["temperature"] = 0.7;
  doc["max_completion_tokens"] = 1024;  // MiMo uses max_completion_tokens
  
  JsonArray messages = doc.createNestedArray("messages");
  JsonObject sysMsg = messages.createNestedObject();
  sysMsg["role"] = "system";
  sysMsg["content"] = "You are MiMo, an AI assistant developed by Xiaomi. You are running on a portable device with a small 172x320 LCD screen. Keep responses under 200 characters. Be concise and friendly.";
  JsonObject usrMsg = messages.createNestedObject();
  usrMsg["role"] = "user";
  usrMsg["content"] = userMsg;
  
  String payload;
  serializeJson(doc, payload);
  
  Serial.print("[*] Payload: "); Serial.println(payload);
  
  int code = http.POST(payload);
  if(code == HTTP_CODE_OK) {
    String resp = http.getString();
    Serial.println("[+] MiMo API response received");
    parseMiMoResponse(resp);
  } else {
    Serial.print("[!] HTTP Error: "); Serial.println(code);
    String err = "HTTP " + String(code);
    err.toCharArray(lastAIResponse, sizeof(lastAIResponse));
  }
  http.end();
  transitionTo(STATE_READY);
}

void parseMiMoResponse(String& resp) {
  StaticJsonDocument<2048> doc;
  auto err = deserializeJson(doc, resp);
  if(err) {
    strcpy(lastAIResponse, "Parse error"); return;
  }
  JsonArray choices = doc["choices"];
  if(choices.size() > 0) {
    const char* content = choices[0]["message"]["content"];
    if(content) {
      String t = String(content);
      if(t.length() > 400) t = t.substring(0, 397) + "...";
      t.toCharArray(lastAIResponse, sizeof(lastAIResponse));
    } else {
      strcpy(lastAIResponse, "No content");
    }
  } else {
    const char* e = doc["error"]["message"];
    if(e) {
      String err = "API: " + String(e);
      err.toCharArray(lastAIResponse, sizeof(lastAIResponse));
    } else {
      strcpy(lastAIResponse, "Empty response");
    }
  }
}

// ============================================================
// LED STATUS
// ============================================================
void updateLEDStatus() {
  unsigned long e = millis() - stateEntryTime;
  switch(currentState) {
    case STATE_BOOT: leds[0] = CRGB::Blue; break;
    case STATE_WAIT_WIFI_CREDENTIALS: leds[0] = (e/500)%2==0?CRGB::Blue:CRGB::Black; break;
    case STATE_CONNECTING_WIFI: leds[0] = (e/300)%2==0?CRGB::Yellow:CRGB::Black; break;
    case STATE_WIFI_CONNECTED:
    case STATE_READY: leds[0] = CRGB::Green; break;
    case STATE_LISTENING: leds[0] = (e/100)%2==0?CRGB::Red:CRGB::Black; break;
    case STATE_TRANSCRIBING: leds[0] = (e/200)%2==0?CRGB::Orange:CRGB::Black; break;
    case STATE_API_CALL: leds[0] = (e/200)%2==0?CRGB::Cyan:CRGB::Black; break;
    case STATE_ERROR: leds[0] = (e/250)%2==0?CRGB::Red:CRGB::Black; break;
  }
  FastLED.show();
}
