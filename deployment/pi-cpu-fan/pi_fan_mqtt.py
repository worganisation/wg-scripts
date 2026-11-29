"""Expose just the local fan temperature threshold through Home Assistant MQTT discovery."""

from __future__ import annotations

import json
import logging
import os
import signal
import socket
import time
from configparser import Error as ConfigError
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event

import paho.mqtt.client as mqtt
from pi_cpu_fan import (
    MAX_THRESHOLD_C,
    MIN_THRESHOLD_C,
    THRESHOLD_FILE,
    settings,
    threshold_c,
)

LOGGER = logging.getLogger("pi-cpu-fan-mqtt")


def store_threshold(payload: bytes) -> None:
    """Validate and durably replace the threshold without altering local fan mode.

    Args:
        payload: Home Assistant's numeric command payload.

    Raises:
        ValueError: The command is outside the allowed whole-degree range.
        OSError: Writing the local state failed.
    """  # ruff: ignore[docstring-extraneous-exception] -- Persistence errors propagate.
    if len(payload) > 32:  # ruff: ignore[magic-value-comparison]
        raise ValueError("Invalid threshold")

    try:
        value = Decimal(payload.decode("ascii"))
    except InvalidOperation as exc:
        raise ValueError("Invalid threshold") from exc

    if (
        not value.is_finite()
        or not MIN_THRESHOLD_C <= value <= MAX_THRESHOLD_C
        or value != value.to_integral_value()
    ):
        raise ValueError("Invalid threshold")

    with NamedTemporaryFile(dir=THRESHOLD_FILE.parent, delete=False) as temp:
        path = Path(temp.name)
        try:
            temp.write(f"{int(value)}\n".encode("ascii"))
            temp.flush()
            os.fsync(temp.fileno())
            path.replace(THRESHOLD_FILE)
        finally:
            path.unlink(missing_ok=True)

    directory = os.open(THRESHOLD_FILE.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


class FanNumber:
    """One Pi's MQTT number, acknowledged value and subscription state."""

    def __init__(self, host: str, stopping: Event) -> None:
        """Prepare the discovery payload and state for one broker session.

        Args:
            host: Stable short hostname of the enrolled Pi.
            stopping: Session shutdown request shared with the main loop.
        """
        self.stopping = stopping
        self.subscribed = False
        self.previous: float | None = None
        uid = f"{host}_fan_auto_on_threshold"
        prefix = f"/homeassistant/{host}/pi_cpu_fan"
        self.state = f"{prefix}/threshold"
        self.command = f"{self.state}/set"
        self.availability = f"{prefix}/availability"
        self.discovery = f"homeassistant/number/{uid}/config"
        self.spec = json.dumps({
            "name": f"{host} fan auto-on threshold",
            "default_entity_id": f"number.{uid}",
            "unique_id": uid,
            "entity_category": "config",
            "device_class": "temperature",
            "unit_of_measurement": "°C",
            "min": MIN_THRESHOLD_C,
            "max": MAX_THRESHOLD_C,
            "step": 1,
            "mode": "box",
            "command_topic": self.command,
            "state_topic": self.state,
            "availability_topic": self.availability,
            "qos": 1,
            "retain": False,
            "device": {"identifiers": [f"{host}_cpu_fan"], "name": f"{host} CPU fan"},
        })

    def connected(
        self, broker: mqtt.Client, _data: object, _flags: object, code: int
    ) -> None:
        """Subscribe to this Pi's command topic after broker authentication.

        Args:
            broker: Connected MQTT client.
            _data: Unused client context.
            _flags: MQTT connection flags.
            code: MQTT connection result code.
        """
        if code:
            self.stopping.set()
            return

        broker.subscribe(self.command, qos=1)

    def subscription(
        self, broker: mqtt.Client, _data: object, _mid: int, grants: tuple[int, ...]
    ) -> None:
        """Announce discovery after the broker grants the command subscription.

        Args:
            broker: Connected MQTT client.
            _data: Unused client context.
            _mid: Subscription message ID.
            grants: Broker-granted QoS values for the command topic.
        """
        if not grants or grants[0] > 2:  # ruff: ignore[magic-value-comparison]
            LOGGER.error("Fan threshold subscription rejected")
            self.stopping.set()
            return

        broker.publish(self.discovery, self.spec, qos=1, retain=True)
        self.subscribed = True

    def received(
        self, _broker: mqtt.Client, _data: object, message: mqtt.MQTTMessage
    ) -> None:
        """Persist a fresh threshold command and request authoritative readback.

        Args:
            _broker: Connected MQTT client.
            _data: Unused client context.
            message: MQTT application message.
        """
        if message.topic != self.command or message.retain or self.stopping.is_set():
            return

        try:
            store_threshold(message.payload)
        except ValueError:
            LOGGER.warning("Fan threshold command rejected")
        except OSError:
            LOGGER.warning("Fan threshold could not be saved")
            self.stopping.set()
            return

        self.previous = None

    def report(self, client: mqtt.Client) -> None:
        """Publish the locally effective threshold after a command, reconnect or local edit.

        Args:
            client: The authenticated MQTT client.
        """
        if not self.subscribed or self.stopping.is_set():
            return

        try:
            current = threshold_c(settings("controls.ini"))
        except (OSError, ValueError, ConfigError, KeyError):
            LOGGER.warning("Local fan threshold unavailable")
            self.stopping.set()
            return

        if current != self.previous:
            client.publish(self.state, f"{current:g}", qos=1, retain=True)
            client.publish(self.availability, "online", qos=1, retain=True)
            self.previous = current


def main() -> None:
    """Publish discovery and acknowledge persisted commands on a private MQTT connection.

    Raises:
        OSError: The broker or host configuration is unavailable.
        ValueError: A required MQTT setting is empty or invalid.
    """  # ruff: ignore[docstring-extraneous-exception] -- Connection errors propagate.
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    config = settings("mqtt.ini")
    host = socket.gethostname().split(".")[0].lower()

    # Debian Bullseye ships Paho 1.x, which predates callback API selection.
    if hasattr(mqtt, "CallbackAPIVersion"):
        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION1, client_id=f"{host}-cpu-fan"
        )
    else:
        client = mqtt.Client(client_id=f"{host}-cpu-fan")

    if not all(config[key].strip() for key in ("broker", "username", "password")):
        raise ValueError("Set the broker and authenticated Pi credentials")

    client.username_pw_set(config["username"], config["password"])
    stopping = Event()
    number = FanNumber(host, stopping)
    client.will_set(number.availability, "offline", qos=1, retain=True)

    client.on_connect = number.connected
    client.on_subscribe = number.subscription
    client.on_message = number.received
    signal.signal(signal.SIGTERM, lambda _signum, _frame: stopping.set())
    client.connect(config["broker"], config.getint("port", 1883), keepalive=30)

    while not stopping.is_set() and client.loop(timeout=5.0) == mqtt.MQTT_ERR_SUCCESS:
        number.report(client)

    if client.is_connected():
        message = client.publish(number.availability, "offline", qos=1, retain=True)
        deadline = time.monotonic() + 2
        while not message.is_published() and time.monotonic() < deadline:
            if client.loop(timeout=0.2) != mqtt.MQTT_ERR_SUCCESS:
                break

        if message.is_published():
            client.disconnect()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ConfigError, KeyError):
        raise SystemExit(
            "Cannot start the fan threshold MQTT connection; check configuration and broker"
        ) from None
