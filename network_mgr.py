'''
Manages Wi-Fi connectivity and bridges Blynk MQTT messages/events 
to the dustbin controller.
'''

import asyncio
import network
import config
import blynk_mqtt
import settings

class BlynkNetworkManager:
    def __init__(self, controller):
        self.controller = controller
        self.wlan = network.WLAN(network.STA_IF)
        self.wlan.active(True)
        self.mqtt_connected = False

        blynk_mqtt.on_connected = self._on_connected
        blynk_mqtt.on_disconnected = self._on_disconnected
        blynk_mqtt.on_message = self._on_message

    def publish(self, topic, value):
        if not self.mqtt_connected:
            return

        try:
            blynk_mqtt.mqtt.publish(topic, str(value))
        except Exception as e:
            print("MQTT publish error:", e)

    def publish_lid_status(self, is_open):
        self.publish("ds/Lid Status", 1 if is_open else 0)

    def publish_lid_command(self, is_open):
        self.publish("ds/Lid Command", 1 if is_open else 0)

    def sync_lid_state(self, is_open):
        self.publish_lid_status(is_open)
        self.publish_lid_command(is_open)

    def _on_connected(self):
        self.mqtt_connected = True
        print("Blynk MQTT connected!")

        blynk_mqtt.mqtt.publish(
            "get/ds",
            "Lid Command,Close Delay,Operating Mode"
        )

        self.sync_lid_state(self.controller.lid_open)

    def _on_disconnected(self, *args):
        self.mqtt_connected = False
        print("Blynk MQTT disconnected!")

    def _on_message(self, topic, msg):
        if isinstance(topic, bytes):
            topic = topic.decode()
        if isinstance(msg, bytes):
            msg = msg.decode()

        print("Received:", topic, "=", msg)

        try:
            value = int(msg)
        except ValueError:
            print("Invalid MQTT value:", msg)
            return

        if topic == "downlink/ds/Lid Command":
            self.controller.handle_lid_command(value)
        elif topic == "downlink/ds/Close Delay":
            self.controller.set_close_delay(value)
        elif topic == "downlink/ds/Operating Mode":
            self.controller.set_operating_mode(value)

    async def wifi_task(self):
        while True:
            if not self.wlan.isconnected():
                print("Connecting to Wi-Fi...")
                try:
                    self.wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
                except Exception as e:
                    print("Wi-Fi connection error:", e)

                wait_count = 0
                while (
                    not self.wlan.isconnected()
                    and wait_count < settings.WIFI_CONNECT_TIMEOUT_S
                ):
                    await asyncio.sleep(1)
                    wait_count += 1

                if self.wlan.isconnected():
                    print("Wi-Fi connected!")
                    print("IP address:", self.wlan.ifconfig()[0])
                else:
                    print("Wi-Fi connection failed. Retrying...")

            await asyncio.sleep(settings.WIFI_RETRY_DELAY_S)

    async def mqtt_task(self):
        await blynk_mqtt.task()
