// TFT_eSPI User Setup for Waveshare ESP32-C6 LCD 1.47
// Place this file in: Arduino/libraries/TFT_eSPI/User_Setups/
// And reference it in User_Setup_Select.h

#define USER_SETUP_ID 701

// ST7789 driver
#define ST7789_DRIVER

// Display dimensions
#define TFT_WIDTH  172
#define TFT_HEIGHT 320

// Color order
#define TFT_RGB_ORDER TFT_RGB

// Pin connections (ESP32-C6 onboard LCD)
#define TFT_MOSI  6   // SDA
#define TFT_SCLK  7   // SCL
#define TFT_CS    14
#define TFT_DC    15
#define TFT_RST   21
#define TFT_BL    22  // Backlight

// SPI frequency
#define SPI_FREQUENCY  40000000

// No touch screen
#define TOUCH_CS -1

// Load fonts
#define LOAD_GLCD
#define LOAD_FONT2
#define LOAD_FONT4
#define LOAD_FONT6
#define LOAD_FONT7
#define LOAD_FONT8
#define LOAD_GFXFF
#define SMOOTH_FONT
