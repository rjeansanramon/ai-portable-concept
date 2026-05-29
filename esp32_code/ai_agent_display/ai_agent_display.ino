/*
  AI Agent Portable - ESP32-C6 Display Companion
  ================================================
  Waveshare ESP32-C6 LCD 1.47" Display Module
  
  Features:
    - Receives Wi-Fi credentials from Pico via UART
    - Connects to Wi-Fi network
    - Displays AI Agent status and conversation
    - Can query Xiaomi MiMo API directly via OpenRouter
    
  Hardware: Waveshare ESP32-C6-LCD-1.47
  Display: ST7789 172x320 IPS LCD
  
  UART Connection (from Pico):
    - GPIO4 = RX (receives from Pico GP0/TX)
    - GPIO5 = TX (sends to Pico GP1/RX)
    - 3V3 & GND

  LCD Pinout (onboard, fixed):
    - MOSI  -> GPIO6
    - SCLK  -> GPIO7
    - CS    -> GPIO14
    - DC    -> GPIO15
    - RST   -> GPIO21
    - BL    -> GPIO22
    
  RGB LED -> GPIO8

  Author: AI Agent Portable Project
*/

// ============================================================
// INCLUDES
// ============================================================
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <TFT_eSPI.h>
#include <FastLED.h>

// ============================================================
// PIN DEFINITIONS
// ============================================================
// UART (for communication with Pico)
#define PICO_RX_PIN     4   // UART1 RX - receives from Pico TX
#define PICO_TX_PIN     5   // UART1 TX - sends to Pico RX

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

// OpenRouter / Xiaomi MiMo Configuration
// These will be overridden by values received from Pico via UART
char wifiSSID[64]     = "YOUR_WIFI_SSID";
char wifiPassword[64] = "YOUR_WIFI_PASSWORD";
char openRouterKey[128] = "sk-or-v1-YOUR-KEY";

// API Endpoints
const char* OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions";
const char* MIMO_MODEL     = "xiaomi/mimo-v2-pro";

// Timing
#define WIFI_TIMEOUT_MS     20000
#define API_TIMEOUT_MS      30000
#define SCREEN_REFRESH_MS   100

// ============================================================
// GLOBALS
// ============================================================
TFT_eSPI tft = TFT_eSPI();
HardwareSerial picoSerial(1);  // UART1 for Pico communication
CRGB leds[NUM_LEDS];

// State machine
enum SystemState {
  STATE_BOOT,
  STATE_WAIT_WIFI_CREDENTIALS,
  STATE_CONNECTING_WIFI,
  STATE_WIFI_CONNECTED,
  STATE_READY,
  STATE_API_CALL,
  STATE_ERROR
};

SystemState currentState = STATE_BOOT;
SystemState lastState = STATE_BOOT;

// Conversation buffer
char lastUserMessage[256] = "";
char lastAIResponse[512] = "";
char statusMessage[128] = "Booting...";

// Timing
unsigned long lastScreenUpdate = 0;
unsigned long stateEntryTime = 0;
unsigned long bootTime = 0;

// Wi-Fi status
int wifiRetryCount = 0;
#define MAX_WIFI_RETRIES 3

// ============================================================
// SETUP
// ============================================================
void setup() {
  bootTime = millis();
  stateEntryTime = millis();
  
  // Initialize Serial for debugging
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n========================================");
  Serial.println("  AI AGENT PORTABLE - ESP32-C6 Display");
  Serial.println("========================================");
  
  // Initialize RGB LED
  FastLED.addLeds<WS2811, RGB_LED_PIN, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(50);
  leds[0] = CRGB::Blue;  // Boot color
  FastLED.show();
  
  // Initialize UART for Pico communication
  picoSerial.begin(UART_BAUDRATE, SERIAL_8N1, PICO_RX_PIN, PICO_TX_PIN);
  Serial.println("[+] UART initialized for Pico communication");
  
  // Initialize display
  initDisplay();
  
  // Show boot screen
  showBootScreen();
  
  // Send READY signal to Pico
  delay(500);
  picoSerial.println("READY:ESP32-C6-Display-v1.0");
  Serial.println("[+] Sent READY signal to Pico");
  
  // Transition to waiting for Wi-Fi credentials
  transitionTo(STATE_WAIT_WIFI_CREDENTIALS);
}

// ============================================================
// MAIN LOOP
// ============================================================
void loop() {
  // Check for messages from Pico via UART
  handlePicoCommunication();
  
  // Update state machine
  updateStateMachine();
  
  // Update display (throttled)
  if (millis() - lastScreenUpdate > SCREEN_REFRESH_MS) {
    updateDisplay();
    lastScreenUpdate = millis();
  }
  
  // LED status indicator
  updateLEDStatus();
  
  delay(10);
}

// ============================================================
// DISPLAY INITIALIZATION
// ============================================================
void initDisplay() {
  tft.init();
  tft.setRotation(0);  // Portrait mode
  tft.fillScreen(TFT_BLACK);
  
  // Set backlight
  pinMode(TFT_BL_PIN, OUTPUT);
  digitalWrite(TFT_BL_PIN, HIGH);
  
  Serial.println("[+] Display initialized");
}

// ============================================================
// SCREEN RENDERING
// ============================================================
void showBootScreen() {
  tft.fillScreen(TFT_BLACK);
  
  // Title
  tft.setTextColor(TFT_CYAN, TFT_BLACK);
  tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("AI AGENT", DISPLAY_WIDTH/2, 40, 2);
  tft.drawString("PORTABLE", DISPLAY_WIDTH/2, 65, 2);
  
  // Version
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(1);
  tft.drawString("v1.0 | ESP32-C6", DISPLAY_WIDTH/2, 95, 1);
  
  // Divider
  tft.drawLine(10, 115, DISPLAY_WIDTH-10, 115, TFT_DARKGREY);
  
  // Status
  tft.setTextColor(TFT_YELLOW, TFT_BLACK);
  tft.drawString("Initializing...", DISPLAY_WIDTH/2, 140, 1);
  
  // Hardware info
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  tft.setTextDatum(TL_DATUM);
  tft.drawString("LCD: 172x320 ST7789", 10, 180, 1);
  tft.drawString("Wi-Fi 6 Ready", 10, 195, 1);
  tft.drawString("Waiting for Pico...", 10, 210, 1);
}

void updateDisplay() {
  if (currentState == lastState && currentState != STATE_API_CALL) {
    // Only re-render on state change or for dynamic content
    // For API_CALL state, we update continuously for progress
    if (currentState != STATE_API_CALL) return;
  }
  lastState = currentState;
  
  switch (currentState) {
    case STATE_WAIT_WIFI_CREDENTIALS:
      renderWaitWiFiScreen();
      break;
    case STATE_CONNECTING_WIFI:
      renderConnectingScreen();
      break;
    case STATE_WIFI_CONNECTED:
    case STATE_READY:
      renderMainInterface();
      break;
    case STATE_API_CALL:
      renderApiCallScreen();
      break;
    case STATE_ERROR:
      renderErrorScreen();
      break;
    default:
      break;
  }
}

void renderWaitWiFiScreen() {
  tft.fillScreen(TFT_BLACK);
  
  // Header
  tft.setTextColor(TFT_CYAN, TFT_BLACK);
  tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("WAITING", DISPLAY_WIDTH/2, 30, 2);
  
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(1);
  tft.drawString("for Wi-Fi credentials", DISPLAY_WIDTH/2, 55, 1);
  
  // Animated dots
  int dots = ((millis() - stateEntryTime) / 500) % 4;
  String dotStr = "";
  for (int i = 0; i < dots; i++) dotStr += ".";
  tft.setTextColor(TFT_YELLOW, TFT_BLACK);
  tft.drawString("From Pico" + dotStr, DISPLAY_WIDTH/2, 85, 1);
  
  // UART status
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  tft.setTextDatum(TL_DATUM);
  tft.drawString("UART: 115200 baud", 10, 130, 1);
  tft.drawString("RX: GPIO4", 10, 145, 1);
  tft.drawString("TX: GPIO5", 10, 160, 1);
  
  // Time waiting
  unsigned long waited = (millis() - stateEntryTime) / 1000;
  tft.setTextColor(TFT_ORANGE, TFT_BLACK);
  tft.setTextDatum(MC_DATUM);
  tft.drawString(String(waited) + "s elapsed", DISPLAY_WIDTH/2, 200, 1);
  
  // Instructions
  tft.setTextColor(TFT_DARKGREY, TFT_BLACK);
  tft.setTextDatum(TL_DATUM);
  tft.drawString("Plug Pico into PC", 10, 250, 1);
  tft.drawString("to start setup", 10, 265, 1);
}

void renderConnectingScreen() {
  static String lastSSID = "";
  String currentSSID = String(wifiSSID);
  
  // Only clear if SSID changed
  if (currentSSID != lastSSID) {
    tft.fillScreen(TFT_BLACK);
    lastSSID = currentSSID;
  }
  
  // Header
  tft.setTextColor(TFT_YELLOW, TFT_BLACK);
  tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("CONNECTING", DISPLAY_WIDTH/2, 30, 2);
  
  // SSID
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(1);
  tft.drawString(wifiSSID, DISPLAY_WIDTH/2, 60, 1);
  
  // Progress bar animation
  int barWidth = DISPLAY_WIDTH - 20;
  int progress = ((millis() - stateEntryTime) * barWidth) / WIFI_TIMEOUT_MS;
  if (progress > barWidth) progress = barWidth;
  
  // Border
  tft.drawRect(10, 90, barWidth, 15, TFT_WHITE);
  // Fill
  if (progress > 0) {
    tft.fillRect(12, 92, progress - 4, 11, TFT_GREEN);
  }
  
  // Status text
  int elapsed = (millis() - stateEntryTime) / 1000;
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  tft.drawString("Attempt " + String(wifiRetryCount) + "/" + String(MAX_WIFI_RETRIES), 
                 DISPLAY_WIDTH/2, 120, 1);
  tft.drawString(String(elapsed) + "s / " + String(WIFI_TIMEOUT_MS/1000) + "s", 
                 DISPLAY_WIDTH/2, 140, 1);
  
  // Signal strength (if available)
  if (WiFi.status() == WL_CONNECTED) {
    int rssi = WiFi.RSSI();
    String signal = "Signal: " + String(rssi) + " dBm";
    tft.setTextColor(TFT_GREEN, TFT_BLACK);
    tft.drawString(signal, DISPLAY_WIDTH/2, 170, 1);
  }
}

void renderMainInterface() {
  static bool firstRender = true;
  if (firstRender) {
    tft.fillScreen(TFT_BLACK);
    firstRender = false;
  }
  
  // ===== HEADER =====
  tft.fillRect(0, 0, DISPLAY_WIDTH, 35, TFT_DARKGREEN);
  tft.setTextColor(TFT_WHITE, TFT_DARKGREEN);
  tft.setTextSize(1);
  tft.setTextDatum(TL_DATUM);
  tft.drawString("AI Agent", 5, 5, 1);
  tft.setTextDatum(TR_DATUM);
  
  // Wi-Fi signal
  int rssi = WiFi.RSSI();
  String signal = String(rssi) + "dBm";
  tft.drawString(signal, DISPLAY_WIDTH - 5, 5, 1);
  
  // IP Address
  tft.setTextDatum(TL_DATUM);
  tft.setTextColor(TFT_YELLOW, TFT_DARKGREEN);
  tft.drawString(WiFi.localIP().toString(), 5, 20, 1);
  
  // ===== DIVIDER =====
  tft.drawLine(0, 36, DISPLAY_WIDTH, 36, TFT_GREY);
  
  // ===== STATUS AREA =====
  tft.fillRect(0, 37, DISPLAY_WIDTH, 25, TFT_BLACK);
  tft.setTextColor(TFT_CYAN, TFT_BLACK);
  tft.setTextDatum(TL_DATUM);
  tft.drawString(statusMessage, 5, 42, 1);
  
  // ===== CONVERSATION AREA =====
  int convY = 70;
  
  // User message label
  tft.setTextColor(TFT_ORANGE, TFT_BLACK);
  tft.drawString("You:", 5, convY, 1);
  
  // User message (word wrap)
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  drawWrappedText(lastUserMessage, 5, convY + 15, DISPLAY_WIDTH - 10, 12, 1);
  
  // Separator
  int aiY = convY + 60;
  tft.drawLine(5, aiY - 8, DISPLAY_WIDTH - 5, aiY - 8, TFT_DARKGREY);
  
  // AI response label
  tft.setTextColor(TFT_GREEN, TFT_BLACK);
  tft.drawString("MiMo:", 5, aiY, 1);
  
  // AI response (word wrap)
  tft.setTextColor(TFT_LIGHTGREY, TFT_BLACK);
  drawWrappedText(lastAIResponse, 5, aiY + 15, DISPLAY_WIDTH - 10, 12, 1);
  
  // ===== FOOTER =====
  tft.fillRect(0, DISPLAY_HEIGHT - 20, DISPLAY_WIDTH, 20, TFT_DARKGREY);
  tft.setTextColor(TFT_BLACK, TFT_DARKGREY);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("OpenRouter | Xiaomi MiMo", DISPLAY_WIDTH/2, DISPLAY_HEIGHT - 10, 1);
  
  // Uptime
  unsigned long uptime = (millis() - bootTime) / 1000;
  String upStr = String(uptime / 60) + "m " + String(uptime % 60) + "s";
  tft.setTextDatum(TR_DATUM);
  tft.drawString(upStr, DISPLAY_WIDTH - 5, DISPLAY_HEIGHT - 10, 1);
}

void renderApiCallScreen() {
  // Similar to main but with "Thinking..." indicator
  renderMainInterface();
  
  // Overlay thinking indicator
  int centerX = DISPLAY_WIDTH / 2;
  int centerY = DISPLAY_HEIGHT / 2;
  
  tft.fillRect(centerX - 40, centerY - 10, 80, 20, TFT_BLACK);
  tft.drawRect(centerX - 40, centerY - 10, 80, 20, TFT_ORANGE);
  
  tft.setTextColor(TFT_ORANGE, TFT_BLACK);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("THINKING...", centerX, centerY, 1);
}

void renderErrorScreen() {
  tft.fillScreen(TFT_BLACK);
  
  tft.setTextColor(TFT_RED, TFT_BLACK);
  tft.setTextSize(2);
  tft.setTextDatum(MC_DATUM);
  tft.drawString("ERROR", DISPLAY_WIDTH/2, 50, 2);
  
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(1);
  tft.drawString(statusMessage, DISPLAY_WIDTH/2, 90, 1);
  
  tft.setTextColor(TFT_YELLOW, TFT_BLACK);
  tft.drawString("Check UART connection", DISPLAY_WIDTH/2, 130, 1);
  tft.drawString("to Pico and restart", DISPLAY_WIDTH/2, 150, 1);
}

// Helper: Draw wrapped text
void drawWrappedText(const char* text, int x, int y, int maxWidth, int lineHeight, int font) {
  if (!text || strlen(text) == 0) return;
  
  String words = String(text);
  String line = "";
  int currentY = y;
  
  // Simple word wrapping
  int start = 0;
  while (start < words.length() && currentY < DISPLAY_HEIGHT - 30) {
    String testLine = line + words.substring(start, start + 1);
    
    if (tft.textWidth(testLine.c_str(), font) > maxWidth || words[start] == '\n') {
      // Draw current line
      tft.drawString(line, x, currentY, font);
      currentY += lineHeight;
      line = words[start] == '\n' ? "" : String(words[start]);
    } else {
      line += words[start];
    }
    start++;
  }
  
  // Draw remaining
  if (line.length() > 0 && currentY < DISPLAY_HEIGHT - 30) {
    tft.drawString(line, x, currentY, font);
  }
}

// ============================================================
// STATE MACHINE
// ============================================================
void transitionTo(SystemState newState) {
  if (currentState == newState) return;
  
  currentState = newState;
  stateEntryTime = millis();
  lastState = (SystemState)-1;  // Force re-render
  
  switch (newState) {
    case STATE_WAIT_WIFI_CREDENTIALS:
      strcpy(statusMessage, "Waiting for Wi-Fi...");
      Serial.println("[STATE] Waiting for Wi-Fi credentials from Pico");
      break;
      
    case STATE_CONNECTING_WIFI:
      strcpy(statusMessage, "Connecting to Wi-Fi...");
      Serial.println("[STATE] Connecting to Wi-Fi");
      break;
      
    case STATE_WIFI_CONNECTED:
      strcpy(statusMessage, "Wi-Fi Connected!");
      Serial.println("[STATE] Wi-Fi connected");
      break;
      
    case STATE_READY:
      strcpy(statusMessage, "Ready - Ask me anything!");
      Serial.println("[STATE] Ready for AI queries");
      break;
      
    case STATE_API_CALL:
      strcpy(statusMessage, "Talking to MiMo...");
      Serial.println("[STATE] API call in progress");
      break;
      
    case STATE_ERROR:
      Serial.println("[STATE] Error state");
      break;
  }
}

void updateStateMachine() {
  switch (currentState) {
    case STATE_CONNECTING_WIFI:
      handleWiFiConnection();
      break;
      
    case STATE_READY:
      // Ready to accept queries - check for user input
      // Could add button handling here for sending test messages
      break;
      
    default:
      break;
  }
}

// ============================================================
// Wi-Fi HANDLING
// ============================================================
void handleWiFiConnection() {
  // Check if already connected
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("[+] Wi-Fi connected!");
    Serial.print("[+] IP: ");
    Serial.println(WiFi.localIP());
    transitionTo(STATE_WIFI_CONNECTED);
    delay(500);
    transitionTo(STATE_READY);
    return;
  }
  
  // Check timeout
  if (millis() - stateEntryTime > WIFI_TIMEOUT_MS) {
    wifiRetryCount++;
    if (wifiRetryCount >= MAX_WIFI_RETRIES) {
      strcpy(statusMessage, "Wi-Fi failed after 3 attempts");
      transitionTo(STATE_ERROR);
      return;
    }
    
    // Retry
    Serial.println("[!] Wi-Fi timeout, retrying...");
    WiFi.disconnect();
    delay(1000);
    WiFi.begin(wifiSSID, wifiPassword);
    stateEntryTime = millis();  // Reset timer
  }
}

void startWiFiConnection() {
  Serial.print("[*] Connecting to Wi-Fi: ");
  Serial.println(wifiSSID);
  
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(100);
  WiFi.begin(wifiSSID, wifiPassword);
  
  transitionTo(STATE_CONNECTING_WIFI);
}

// ============================================================
// PICO COMMUNICATION (UART)
// ============================================================
void handlePicoCommunication() {
  while (picoSerial.available() > 0) {
    String message = picoSerial.readStringUntil('\n');
    message.trim();
    
    if (message.length() == 0) continue;
    
    Serial.print("[PICO->ESP32] ");
    Serial.println(message);
    
    processPicoMessage(message);
  }
}

void processPicoMessage(String& msg) {
  // Parse message format: "TYPE|data1|data2|..."
  
  if (msg.startsWith("WIFI|")) {
    // Wi-Fi credentials: "WIFI|SSID|PASSWORD"
    int firstSep = msg.indexOf('|');
    int secondSep = msg.indexOf('|', firstSep + 1);
    
    if (firstSep > 0 && secondSep > firstSep) {
      String ssid = msg.substring(firstSep + 1, secondSep);
      String pass = msg.substring(secondSep + 1);
      
      ssid.toCharArray(wifiSSID, sizeof(wifiSSID));
      pass.toCharArray(wifiPassword, sizeof(wifiPassword));
      
      Serial.print("[+] Wi-Fi SSID: ");
      Serial.println(wifiSSID);
      Serial.print("[+] Wi-Fi Password: ");
      Serial.println("********");
      
      // Start Wi-Fi connection
      startWiFiConnection();
    }
  }
  else if (msg.startsWith("APIKEY|")) {
    // OpenRouter API key: "APIKEY|key"
    int sep = msg.indexOf('|');
    if (sep > 0) {
      String key = msg.substring(sep + 1);
      key.toCharArray(openRouterKey, sizeof(openRouterKey));
      Serial.println("[+] OpenRouter API key received");
    }
  }
  else if (msg.startsWith("QUERY|")) {
    // User query: "QUERY|message"
    int sep = msg.indexOf('|');
    if (sep > 0) {
      String query = msg.substring(sep + 1);
      query.toCharArray(lastUserMessage, sizeof(lastUserMessage));
      
      // Call MiMo API
      callMiMoAPI(query);
    }
  }
  else if (msg.startsWith("STATUS|")) {
    // Status update from Pico
    int sep = msg.indexOf('|');
    if (sep > 0) {
      String status = msg.substring(sep + 1);
      status.toCharArray(statusMessage, sizeof(statusMessage));
    }
  }
  else {
    // Unknown message - display as status
    msg.toCharArray(statusMessage, sizeof(statusMessage));
  }
}

// ============================================================
// XIAOMI MIMO API (via OpenRouter)
// ============================================================
void callMiMoAPI(String& userMessage) {
  if (WiFi.status() != WL_CONNECTED) {
    strcpy(lastAIResponse, "Error: No Wi-Fi connection");
    return;
  }
  
  if (strlen(openRouterKey) < 10) {
    strcpy(lastAIResponse, "Error: No API key configured");
    return;
  }
  
  transitionTo(STATE_API_CALL);
  
  Serial.println("[*] Calling Xiaomi MiMo via OpenRouter...");
  
  HTTPClient http;
  http.setTimeout(API_TIMEOUT_MS);
  
  // Configure HTTPS (skip cert verification for simplicity)
  http.begin(OPENROUTER_URL);
  
  // Headers
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Authorization", String("Bearer ") + openRouterKey);
  http.addHeader("HTTP-Referer", "https://ai-agent-portable.local");
  http.addHeader("X-Title", "AI Agent Portable");
  
  // JSON payload
  StaticJsonDocument<1024> doc;
  doc["model"] = MIMO_MODEL;
  doc["temperature"] = 0.7;
  doc["max_tokens"] = 1024;
  
  JsonArray messages = doc.createNestedArray("messages");
  
  // System message
  JsonObject sysMsg = messages.createNestedObject();
  sysMsg["role"] = "system";
  sysMsg["content"] = "You are a helpful AI assistant running on a portable device. Keep responses concise (under 200 chars) for display on a small 172x320 LCD screen.";
  
  // User message
  JsonObject userMsg = messages.createNestedObject();
  userMsg["role"] = "user";
  userMsg["content"] = userMessage;
  
  String payload;
  serializeJson(doc, payload);
  
  Serial.print("[*] Payload: ");
  Serial.println(payload);
  
  // Send request
  int httpCode = http.POST(payload);
  
  if (httpCode == HTTP_CODE_OK) {
    String response = http.getString();
    Serial.println("[+] API response received");
    
    // Parse response
    parseMiMoResponse(response);
  } else {
    Serial.print("[!] HTTP Error: ");
    Serial.println(httpCode);
    String errorMsg = "HTTP Error: " + String(httpCode);
    errorMsg.toCharArray(lastAIResponse, sizeof(lastAIResponse));
  }
  
  http.end();
  
  transitionTo(STATE_READY);
}

void parseMiMoResponse(String& response) {
  StaticJsonDocument<2048> doc;
  DeserializationError error = deserializeJson(doc, response);
  
  if (error) {
    Serial.print("[!] JSON parse error: ");
    Serial.println(error.c_str());
    strcpy(lastAIResponse, "Error parsing response");
    return;
  }
  
  // Extract content from choices[0].message.content
  JsonArray choices = doc["choices"];
  if (choices.size() > 0) {
    const char* content = choices[0]["message"]["content"];
    if (content) {
      // Truncate for display
      String truncated = String(content);
      if (truncated.length() > 400) {
        truncated = truncated.substring(0, 397) + "...";
      }
      truncated.toCharArray(lastAIResponse, sizeof(lastAIResponse));
      Serial.print("[+] AI Response: ");
      Serial.println(lastAIResponse);
    } else {
      strcpy(lastAIResponse, "No content in response");
    }
  } else {
    // Check for error
    const char* errorMsg = doc["error"]["message"];
    if (errorMsg) {
      String err = "API Error: " + String(errorMsg);
      err.toCharArray(lastAIResponse, sizeof(lastAIResponse));
    } else {
      strcpy(lastAIResponse, "Empty response from API");
    }
  }
}

// ============================================================
// LED STATUS
// ============================================================
void updateLEDStatus() {
  unsigned long elapsed = millis() - stateEntryTime;
  
  switch (currentState) {
    case STATE_BOOT:
      leds[0] = CRGB::Blue;
      break;
      
    case STATE_WAIT_WIFI_CREDENTIALS:
      // Blink blue
      leds[0] = (elapsed / 500) % 2 == 0 ? CRGB::Blue : CRGB::Black;
      break;
      
    case STATE_CONNECTING_WIFI:
      // Blink yellow
      leds[0] = (elapsed / 300) % 2 == 0 ? CRGB::Yellow : CRGB::Black;
      break;
      
    case STATE_WIFI_CONNECTED:
    case STATE_READY:
      // Solid green
      leds[0] = CRGB::Green;
      break;
      
    case STATE_API_CALL:
      // Blink cyan
      leds[0] = (elapsed / 200) % 2 == 0 ? CRGB::Cyan : CRGB::Black;
      break;
      
    case STATE_ERROR:
      // Blink red
      leds[0] = (elapsed / 250) % 2 == 0 ? CRGB::Red : CRGB::Black;
      break;
  }
  
  FastLED.show();
}
