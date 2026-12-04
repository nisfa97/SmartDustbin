# Smart Dustbin (ESP32 MicroPython + Blynk MQTT)

An IoT-enabled automatic smart dustbin built with **MicroPython** on an **ESP32** and integrated with **Blynk.Cloud** over secure MQTT (TLS). It supports hands-free ultrasonic lid opening with hysteresis filtering, configurable auto-close delays, multiple operating modes, and real-time bidirectional state syncing with the Blynk app.

---

## Features

* **Hands-Free Ultrasonic Control (Auto Mode):**
  * Opens the lid automatically when an object enters the detection zone (`<= 20 cm`).
  * Uses a hysteresis band (`20–25 cm`) and continuous departure confirmation (`300 ms`) to prevent jittery false triggers.
  * Compensates for departure confirmation latency so the lid closes right on schedule according to the configured close delay.
  * Handles rapid hand withdrawals gracefully, including echo dropouts (`None` readings) and long-range background readings (`> 25 cm`).
* **Three Operating Modes:**
  * **Auto (`0`):** Ultrasonic sensor controls the lid automatically; manual Blynk open commands act as temporary overrides using the close delay timer.
  * **Manual (`1`):** Ultrasonic sensor is bypassed; lid opens and closes strictly via the Blynk app toggle button.
  * **Maintenance (`2`):** Disables all sensor triggers and remote lid commands, keeping the lid safely closed.
* **Bidirectional Blynk Sync:**
  * Automatically syncs `Lid Status` and `Lid Command` back to Blynk whenever the lid opens or closes (whether triggered by the ultrasonic sensor, close timer, mode switch, or app button).
  * Fetches stored dashboard settings (`Lid Command`, `Close Delay`, `Operating Mode`) upon MQTT connection.

---

## Project Structure

```text
/
├── main.py            # Application entry point, asyncio task runner, and PWM cleanup
├── settings.py        # GPIO pins, PWM duty limits, distance thresholds, and timing constants
├── hardware.py        # Hardware abstraction for HC-SR04 ultrasonic sensor, servo PWM, and status LED
├── controller.py      # Core state machine, departure confirmation, close timer, and debug timing logs
├── network_mgr.py     # Wi-Fi auto-reconnect manager and Blynk MQTT event/message bridge
├── config.py          # Wi-Fi credentials and Blynk device credentials (user-configured)
├── blynk_mqtt.py      # Official Blynk MQTT client library with NTP sync and TLS support
└── ISRG_Root_X1.der   # Root CA certificate for secure TLS connection to blynk.cloud
```

---

## Hardware Wiring (ESP32)

| Component | ESP32 Pin | Notes |
| :--- | :--- | :--- |
| **HC-SR04 `TRIG`** | `GPIO 2` | Ultrasonic trigger output |
| **HC-SR04 `ECHO`** | `GPIO 4` | Ultrasonic echo input *(use a voltage divider if powered at 5 V)* |
| **Servo Signal** | `GPIO 13` | 50 Hz PWM (`0°` = closed, `90°` = open) |
| **Status LED** | `GPIO 26` | Turns `ON` when lid is open, `OFF` when closed |

*(Default pins can be customized in `settings.py`.)*

---

## Blynk Datastream Setup

Configure the following datastreams in your **Blynk.Console** template (names are case-sensitive):

| Datastream Name | Data Type | Values / Range | Widget Suggestion | Direction |
| :--- | :--- | :--- | :--- | :--- |
| `Lid Status` | Integer | `0` = Closed, `1` = Open | LED Indicator | Device $\rightarrow$ App (`ds/Lid Status`) |
| `Lid Command` | Integer | `0` = Close, `1` = Open | Switch / Button | Bidirectional (`downlink/ds/Lid Command` & `ds/Lid Command`) |
| `Operating Mode` | Integer | `0` = Auto, `1` = Manual, `2` = Maintenance | Segmented Switch | App $\rightarrow$ Device (`downlink/ds/Operating Mode`) |
| `Close Delay` | Integer | `1` to `60` (seconds) | Slider / Number Input | App $\rightarrow$ Device (`downlink/ds/Close Delay`) |

> **Tip:** Enable **Sync with latest server value** in each datastream's **Advanced Settings** on Blynk.Console so the ESP32 restores your last selected mode and close delay on boot.

---

## Installation & Setup

1. **Flash MicroPython** onto your ESP32 (v1.20+ recommended, tested on v1.29.0).
2. **Configure `config.py`** with your Wi-Fi and Blynk device details:
   ```python
   WIFI_SSID = "your-wifi-ssid"
   WIFI_PASSWORD = "your-wifi-password"

   BLYNK_TEMPLATE_ID = "TMPLxxxxxx"
   BLYNK_TEMPLATE_NAME = "SmartDustbin"
   BLYNK_AUTH_TOKEN = "your-blynk-auth-token"

   BLYNK_MQTT_BROKER = "blynk.cloud"
   ```
3. **Upload all project files** (`main.py`, `settings.py`, `hardware.py`, `controller.py`, `network_mgr.py`, `config.py`, `blynk_mqtt.py`, and `ISRG_Root_X1.der`) to the root directory (`/`) of the ESP32 using Thonny, `mpremote`, or `ampy`.
4. **Reset the ESP32.** The device will connect to Wi-Fi, synchronize UTC time via NTP, establish a TLS MQTT connection to Blynk.Cloud, and enter the main async control loop.

---

## Tuning Parameters (`settings.py`)

* `DETECTION_CM = 20`: Distance threshold to trigger lid opening.
* `DEPARTURE_CM = 25`: Distance threshold required to start the departure confirmation window.
* `DEPARTURE_CONFIRM_MS = 300`: Duration readings must remain `> 25 cm` (or lost echo after detection) before starting the close timer.
* `DEFAULT_DELAY_S = 5`: Fallback close delay in seconds before Blynk syncs.
* `CLOSED_ANGLE = 0` / `OPEN_ANGLE = 90`: Servo angles for closed and open lid positions.