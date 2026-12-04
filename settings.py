'''
Holds all configuration constants and mode definitions 
in one place so you can tune thresholds without touching logic.
'''

# ==========================================
# HARDWARE PINS & PWM
# ==========================================

TRIG_PIN = 2
ECHO_PIN = 4
LED_PIN = 26
SERVO_PIN = 13

SERVO_FREQ = 50
MIN_DUTY = 1638
MAX_DUTY = 7864
CLOSED_ANGLE = 0
OPEN_ANGLE = 90


# ==========================================
# ULTRASONIC SENSOR THRESHOLDS
# ==========================================

DETECTION_CM = 20
DEPARTURE_CM = 25

# Object must remain beyond departure threshold continuously (ms).
DEPARTURE_CONFIRM_MS = 300

# Physical measurement range accepted from the sensor (cm).
MIN_VALID_DISTANCE_CM = 2
MAX_VALID_DISTANCE_CM = 400

# Distances above this value are published, but ignored for lid control.
MAX_CONTROL_DISTANCE_CM = 100


# ==========================================
# OPERATING MODES
# ==========================================

MODE_AUTO = 0
MODE_MANUAL = 1       # Control through Blynk app only
MODE_MAINTENANCE = 2  # Disable all sensors & lid actuation


# ==========================================
# TIMING & PUBLISH INTERVALS
# ==========================================

DEFAULT_DELAY_S = 5
MIN_DELAY_S = 1
MAX_DELAY_S = 60

LOOP_DELAY_MS = 100
WIFI_RETRY_DELAY_S = 5
WIFI_CONNECT_TIMEOUT_S = 10

DISTANCE_PUBLISH_MS = 1000
UPTIME_PUBLISH_MS = 5000
