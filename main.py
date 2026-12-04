'''
Wires the components together, runs the asyncio event loop, and 
cleans up PWM resources on exit.
'''

import asyncio
import settings
from hardware import DustbinHardware
from controller import DustbinController
from network_mgr import BlynkNetworkManager

async def main():
    print()
    print("Smart Dustbin MQTT Application")
    print("Operating mode: Automatic")
    print("Detection threshold:", settings.DETECTION_CM, "cm")
    print("Departure threshold:", settings.DEPARTURE_CM, "cm")
    print("Maximum control distance:", settings.MAX_CONTROL_DISTANCE_CM, "cm")
    print("Departure confirmation:", settings.DEPARTURE_CONFIRM_MS, "ms")

    hw = DustbinHardware()
    controller = DustbinController(hw)
    net_mgr = BlynkNetworkManager(controller)
    controller.attach_network(net_mgr)

    print("Connecting to MQTT broker...")
    try:
        await asyncio.gather(
            net_mgr.wifi_task(),
            net_mgr.mqtt_task(),
            controller.run()
        )
    finally:
        hw.deinit()


try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("Application stopped")
