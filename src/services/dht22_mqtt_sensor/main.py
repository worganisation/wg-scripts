"""Module to take readings from DHT22 and report them to HA."""

from __future__ import annotations

from contextlib import suppress
from json import dumps
from os import environ
from time import sleep
from typing import TYPE_CHECKING, Final

import pigpio
from wg_utilities.decorators import process_exception
from wg_utilities.devices.dht22 import DHT22Sensor
from wg_utilities.loggers import get_streaming_logger
from wg_utilities.utils import mqtt

if TYPE_CHECKING:
    from paho.mqtt.client import Client, ConnectFlags
    from paho.mqtt.properties import Properties
    from paho.mqtt.reasoncodes import ReasonCode

LOGGER = get_streaming_logger(__name__)

LOOP_DELAY_SECONDS: Final = 30

DHT22_PIN: Final[int] = int(environ["DHT22_PIN"])

MQTT_TOPIC = f"/homeassistant/{mqtt.HOSTNAME}/dht22"


def publish_discovery(
    client: Client,
    _userdata: object,
    _flags: ConnectFlags,
    reason_code: ReasonCode,
    _properties: Properties | None,
) -> None:
    """Advertise both ambient sensors whenever the MQTT connection opens.

    Args:
        client: Connected MQTT publisher.
        _userdata: User data supplied by Paho.
        _flags: Broker connection flags.
        reason_code: Broker connection result.
        _properties: MQTT connection properties.
    """
    if reason_code.is_failure:
        LOGGER.error("MQTT connection failed: %s", reason_code)
        return

    hostname = mqtt.HOSTNAME
    display_name = "OctoPi" if hostname == "octopi" else hostname
    for metric, unit, icon in (
        ("temperature", "°C", "mdi:thermometer"),
        ("humidity", "%", "mdi:water-percent"),
    ):
        unique_id = f"{hostname}_ambient_{metric}"
        config = {
            "unique_id": unique_id,
            "default_entity_id": f"sensor.{unique_id}",
            "name": f"{display_name} Ambient {metric.title()}",
            "state_topic": MQTT_TOPIC,
            "json_attributes_topic": MQTT_TOPIC,
            "value_template": "{{ value_json." + metric + " }}",
            "unit_of_measurement": unit,
            "icon": icon,
            "state_class": "measurement",
            "force_update": True,
        }
        client.publish(
            f"homeassistant/sensor/{unique_id}/config",
            payload=dumps(config),
            qos=1,
            retain=True,
        )


@process_exception(logger=LOGGER)
def main() -> None:
    """Take temp/humidity readings and upload them to HA."""
    pi = pigpio.pi()
    dht22 = DHT22Sensor(pi, DHT22_PIN)

    mqtt.CLIENT.on_connect = publish_discovery
    mqtt.CLIENT.connect(mqtt.MQTT_HOST)
    mqtt.CLIENT.loop_start()

    for _ in range(120):
        if mqtt.CLIENT.is_connected():
            break

        LOGGER.info("Waiting for connection to MQTT broker...")
        sleep(1)

    with suppress(KeyboardInterrupt):
        while mqtt.CLIENT.is_connected():
            dht22.trigger()
            sleep(1)

            temp = round(dht22.temperature, 2)
            rhum = round(dht22.humidity, 2)

            if temp == float(dht22.DEFAULT_TEMP_VALUE) or rhum == float(
                dht22.DEFAULT_RHUM_VALUE,
            ):
                LOGGER.warning("Bad reading from DHT22 on pin %i", DHT22_PIN)
                sleep(LOOP_DELAY_SECONDS)
                continue

            payload = dumps({"temperature": temp, "humidity": rhum})

            msg = mqtt.CLIENT.publish(
                MQTT_TOPIC,
                payload=payload,
                qos=0,
                retain=False,
            )

            msg.wait_for_publish(timeout=5)

            if msg.is_published():
                LOGGER.debug("Published DHT22 reading to %s: %s", MQTT_TOPIC, payload)
            else:
                LOGGER.error(
                    "Failed to publish DHT22 reading to %s: %s",
                    MQTT_TOPIC,
                    payload,
                )

            sleep(LOOP_DELAY_SECONDS)

    LOGGER.info("Shutting down DHT22 sensor")
    pi.stop()

    mqtt.CLIENT.disconnect()
    mqtt.CLIENT.loop_stop()

    LOGGER.info("Disconnected from MQTT broker, exiting")
    raise SystemExit


if __name__ == "__main__":
    main()
