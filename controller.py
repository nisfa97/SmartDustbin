'''
Contains the core smart dustbin state machine: lid open/close transitions, 
hysteresis (20–25 cm), continuous departure confirmation, close countdown timer, 
and periodic telemetry.
'''

import asyncio
import time
import settings


class DustbinController:
    def __init__(self, hw):
        self.hw = hw
        self.network = None

        self.close_delay_s = settings.DEFAULT_DELAY_S
        self.lid_open = False
        self.operating_mode = settings.MODE_AUTO

        self.close_deadline_ms = 0
        self.close_timer_active = False

        self.object_detected = False
        self.departure_start_ms = None

        # Debug timing anchors (ms)
        self._departure_window_start_ms = None
        self._timer_started_ms = None
        self._last_departure_ms = None

        self.last_distance = None

    def attach_network(self, network_mgr):
        self.network = network_mgr

    def _reset_presence_tracking(self):
        self.object_detected = False
        self.departure_start_ms = None
        self._departure_window_start_ms = None

    def start_close_timer(self, reason="", offset_ms=0):
        now_ms = time.ticks_ms()
        delay_ms = max(0, self.close_delay_s * 1000 - offset_ms)
        self._timer_started_ms = now_ms
        self.close_deadline_ms = time.ticks_add(now_ms, delay_ms)
        self.close_timer_active = True
        print(
            "[DEBUG] Close timer set:",
            delay_ms,
            "ms (",
            round(delay_ms / 1000, 2),
            "s) | configured:",
            self.close_delay_s,
            "s | offset:",
            offset_ms,
            "ms | reason:",
            reason,
        )

    def cancel_close_timer(self):
        if self.close_timer_active:
            self.close_timer_active = False
            self._timer_started_ms = None
            print("Closing countdown cancelled")

    def open_lid(self, reason="", start_timer=True):
        if self.operating_mode == settings.MODE_MAINTENANCE:
            return

        if not self.lid_open:
            self.hw.set_angle(settings.OPEN_ANGLE)
            self.hw.set_led(True)
            self.lid_open = True
            self._last_departure_ms = None
            print("Lid OPEN:", reason)
            if self.network:
                self.network.sync_lid_state(True)

        if start_timer:
            self.start_close_timer(reason)
        else:
            self.cancel_close_timer()

    def close_lid(self, reason="", now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()

        if self._timer_started_ms is not None:
            timer_elapsed_ms = time.ticks_diff(now_ms, self._timer_started_ms)
            print(
                "[DEBUG] Close timer elapsed:",
                timer_elapsed_ms,
                "ms (",
                round(timer_elapsed_ms / 1000, 2),
                "s)"
            )

        if self._last_departure_ms is not None:
            since_departure_ms = time.ticks_diff(now_ms, self._last_departure_ms)
            print(
                "[DEBUG] Total time from departure start to lid close:",
                since_departure_ms,
                "ms (",
                round(since_departure_ms / 1000, 2),
                "s) | target close_delay_s:",
                self.close_delay_s,
                "s",
            )

        self.close_timer_active = False
        self.departure_start_ms = None
        self._departure_window_start_ms = None
        self._timer_started_ms = None
        self._last_departure_ms = None

        if self.lid_open:
            self.hw.set_angle(settings.CLOSED_ANGLE)
            self.hw.set_led(False)
            self.lid_open = False
            print("Lid CLOSED:", reason)
            if self.network:
                self.network.sync_lid_state(False)

    def handle_lid_command(self, value):
        if self.operating_mode == settings.MODE_MAINTENANCE:
            print("Lid command ignored: Maintenance mode")
            if self.network:
                self.network.publish_lid_command(self.lid_open)
            return

        if value == 1:
            if self.operating_mode == settings.MODE_MANUAL:
                self.open_lid("Blynk manual command", start_timer=False)
            else:
                self.open_lid("Blynk command", start_timer=True)
        elif value == 0:
            self._reset_presence_tracking()
            self.close_lid("Blynk command")

    def set_close_delay(self, value):
        self.close_delay_s = max(
            settings.MIN_DELAY_S,
            min(settings.MAX_DELAY_S, value)
        )
        print("Close delay updated:", self.close_delay_s, "seconds")

    def set_operating_mode(self, mode):
        if mode not in (
            settings.MODE_AUTO,
            settings.MODE_MANUAL,
            settings.MODE_MAINTENANCE
        ):
            print("Invalid operating mode:", mode)
            return

        self.operating_mode = mode
        self._reset_presence_tracking()
        print("Operating mode:", self.operating_mode)

        if self.operating_mode == settings.MODE_MAINTENANCE:
            self.close_lid("Maintenance mode")
        elif self.operating_mode == settings.MODE_MANUAL:
            self.cancel_close_timer()
        elif self.operating_mode == settings.MODE_AUTO and self.lid_open:
            self.start_close_timer("Returned to automatic mode")

    def _process_auto_distance(self, distance, current_ms):
        if distance <= settings.DETECTION_CM:
            if not self.object_detected:
                print("Object detected:", self.last_distance, "cm")

            self.object_detected = True
            self.departure_start_ms = None
            self._departure_window_start_ms = None

            if not self.lid_open:
                self.open_lid(
                    "Object detected: " + str(self.last_distance) + " cm",
                    start_timer=False
                )
            elif self.close_timer_active:
                self.cancel_close_timer()

        elif distance > settings.DEPARTURE_CM:
            if self.object_detected:
                if self.departure_start_ms is None:
                    self.departure_start_ms = current_ms
                    self._departure_window_start_ms = current_ms
                    print(
                        "[DEBUG] Departure window started at t =",
                        current_ms,
                        "ms | dist:",
                        self.last_distance,
                        "cm",
                    )
                else:
                    departure_duration = time.ticks_diff(
                        current_ms,
                        self.departure_start_ms
                    )
                    if departure_duration >= settings.DEPARTURE_CONFIRM_MS:
                        window_start = self._departure_window_start_ms
                        self._reset_presence_tracking()
                        self._last_departure_ms = window_start
                        print(
                            "[DEBUG] Departure confirmed after:",
                            departure_duration,
                            "ms | dist:",
                            self.last_distance,
                            "cm",
                        )
                        if self.lid_open:
                            self.start_close_timer(
                                "Object left detection area",
                                offset_ms=departure_duration
                            )
        else:
            # Hysteresis band: 20-25 cm
            if self.departure_start_ms is not None:
                print("[DEBUG] Departure reset inside 20-25 cm hysteresis band")
            self.departure_start_ms = None
            self._departure_window_start_ms = None

    def _process_close_timer(self, current_ms):
        if (
            self.lid_open
            and self.close_timer_active
            and self.operating_mode != settings.MODE_MAINTENANCE
        ):
            if time.ticks_diff(current_ms, self.close_deadline_ms) >= 0:
                self.close_lid("Timer expired", now_ms=current_ms)

    async def run(self):
        while True:
            current_ms = time.ticks_ms()
            distance = self.hw.measure_dist_cm()

            if distance is not None:
                self.last_distance = round(distance, 1)
                if self.operating_mode == settings.MODE_AUTO:
                    self._process_auto_distance(distance, current_ms)
            elif self.operating_mode == settings.MODE_AUTO and self.object_detected:
                # Treat lost echo after detection as possible rapid departure
                if self.departure_start_ms is None:
                    self.departure_start_ms = current_ms
                    self._departure_window_start_ms = current_ms
                    print("[DEBUG] Departure window started (None reading) at t =", current_ms, "ms")
                else:
                    departure_duration = time.ticks_diff(
                        current_ms,
                        self.departure_start_ms
                    )
                    if departure_duration >= settings.DEPARTURE_CONFIRM_MS:
                        window_start = self._departure_window_start_ms
                        self._reset_presence_tracking()
                        self._last_departure_ms = window_start
                        print(
                            "[DEBUG] Departure confirmed after None readings:",
                            departure_duration,
                            "ms"
                        )
                        if self.lid_open:
                            self.start_close_timer(
                                "Object left detection area (echo lost)",
                                offset_ms=departure_duration
                            )

            self._process_close_timer(current_ms)
            await asyncio.sleep_ms(settings.LOOP_DELAY_MS)
