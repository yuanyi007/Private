/**
 * PUBG Recoil Control — Arduino Firmware
 * ========================================
 * Target: Arduino Pro Micro (ATmega32U4, 5V/16MHz)
 * Purpose: Receives 3-byte binary frames over Serial (115200 baud)
 *          and emits HID mouse movements. Firmware spoofs USB
 *          descriptors to appear as a Logitech G300s gaming mouse.
 *
 * Protocol:
 *   [0xAA, dx, dy]  —  dx/dy are signed 8-bit (-128..127)
 *   If dx or dy exceeds ±127, the host must split it into
 *   multiple frames sent in rapid succession.
 *
 * USB Descriptor Spoofing:
 *   VID  = 0x046D (Logitech)
 *   PID  = 0xC077 (G300s)
 *   Product = "Gaming Mouse"
 *   Manufacturer = "Logitech"
 *
 * IMPORTANT: Before flashing, you MUST modify the Arduino
 * boards.txt file (or board definition) to override USB
 * identifiers. See the companion boards.txt snippet in this
 * directory, or follow the instructions in README.md.
 */

#include <Mouse.h>
#include <avr/wdt.h>

// ---------------------------------------------------------------------------
// Configuration
// ---------------------------------------------------------------------------
const unsigned long SERIAL_BAUD = 115200;
const uint8_t      FRAME_SYNC   = 0xAA;  // Start-of-frame marker
const uint8_t      FRAME_SIZE   = 3;     // [sync, dx, dy]
const unsigned long WDT_TIMEOUT  = WDTO_1S; // Watchdog: 1 second

const int LED_PIN = 17; // Built-in LED on Pro Micro (RX LED on pin 17)

// ---------------------------------------------------------------------------
// Buffer for incoming serial data
// ---------------------------------------------------------------------------
uint8_t serial_buffer[FRAME_SIZE];
uint8_t buffer_index = 0;
bool    frame_synced = false;

// ---------------------------------------------------------------------------
// LED heartbeat state
// ---------------------------------------------------------------------------
unsigned long last_heartbeat = 0;
bool          heartbeat_state = false;

// ---------------------------------------------------------------------------
// Setup
// ---------------------------------------------------------------------------
void setup() {
  // --- Initialize hardware ---
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  // --- Start Serial ---
  Serial.begin(SERIAL_BAUD);
  // Flush any garbage that may be in the buffer on startup
  while (Serial.available()) {
    Serial.read();
  }

  // --- Start USB HID Mouse ---
  Mouse.begin();

  // --- Enable Watchdog ---
  // wdt_enable() takes a timeout constant from <avr/wdt.h>.
  // WDTO_1S = 1 second timeout.
  wdt_enable(WDT_TIMEOUT);

  // --- Blink LED twice to signal ready ---
  blinkLED(2, 150);

  buffer_index = 0;
  frame_synced = false;
}

// ---------------------------------------------------------------------------
// Main Loop
// ---------------------------------------------------------------------------
void loop() {
  // --- Kick the watchdog ---
  wdt_reset();

  // --- LED heartbeat (1 Hz) ---
  heartbeat();

  // --- Process incoming serial data ---
  while (Serial.available() > 0) {
    uint8_t byte_in = Serial.read();
    processByte(byte_in);
  }
}

// ---------------------------------------------------------------------------
// Process a single byte from the serial stream
// ---------------------------------------------------------------------------
void processByte(uint8_t b) {
  if (!frame_synced) {
    // Hunt for the sync byte 0xAA
    if (b == FRAME_SYNC) {
      frame_synced = true;
      buffer_index = 1;          // Next byte goes to position 1 (dx)
      serial_buffer[0] = b;      // Store sync byte
    }
    // else: discard byte, keep hunting
    return;
  }

  // We are inside a frame — store the byte
  serial_buffer[buffer_index] = b;
  buffer_index++;

  // Once we have 3 bytes, process the frame
  if (buffer_index >= FRAME_SIZE) {
    // Verify the sync byte is still correct (paranoia check)
    if (serial_buffer[0] == FRAME_SYNC) {
      int8_t dx = (int8_t)serial_buffer[1];
      int8_t dy = (int8_t)serial_buffer[2];
      Mouse.move(dx, dy);
    }
    // Reset for next frame
    buffer_index = 0;
    frame_synced = false;
  }
}

// ---------------------------------------------------------------------------
// LED heartbeat: 1 Hz blink to show firmware is alive
// ---------------------------------------------------------------------------
void heartbeat() {
  unsigned long now = millis();
  if (now - last_heartbeat >= 500) {
    last_heartbeat = now;
    heartbeat_state = !heartbeat_state;
    digitalWrite(LED_PIN, heartbeat_state ? HIGH : LOW);
  }
}

// ---------------------------------------------------------------------------
// Blink LED a given number of times
// ---------------------------------------------------------------------------
void blinkLED(int times, int delay_ms) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_PIN, HIGH);
    delay(delay_ms);
    digitalWrite(LED_PIN, LOW);
    if (i < times - 1) {
      delay(delay_ms);
    }
  }
}
