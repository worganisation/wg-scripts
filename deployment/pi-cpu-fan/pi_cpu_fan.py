"""Operate a Pi CPU fan from its local thermal sensor and controls."""

from __future__ import annotations

import logging
import signal
import time
from configparser import ConfigParser, SectionProxy
from configparser import Error as ConfigError
from pathlib import Path
from threading import Event

from RPi import GPIO

CONFIG_DIR = Path("/etc/pi-cpu-fan")
THRESHOLD_FILE = Path("/var/lib/pi-cpu-fan/threshold_c")
THERMAL = Path("/sys/class/thermal/thermal_zone0/temp")
POLL_SECONDS = 5
DWELL_SECONDS = 300
EMERGENCY_C = 80
RECOVER_C = 75
MIN_THRESHOLD_C = 20
MAX_THRESHOLD_C = 100
MAX_SENSOR_C = 125
MAX_HEADER_BCM = 27
LOGGER = logging.getLogger("pi-cpu-fan")


def settings(name: str) -> SectionProxy:
    """Read the fan section of a local INI file.

    Args:
        name: Configuration filename under /etc/pi-cpu-fan.

    Returns:
        The fan section from a freshly read file.

    Raises:
        OSError: The file could not be read.
        ConfigError: The file is malformed.
        KeyError: The fan section is missing.
    """  # ruff: ignore[docstring-extraneous-exception] -- File and parser errors propagate to the caller.
    parser = ConfigParser(interpolation=None)
    with (CONFIG_DIR / name).open(encoding="utf-8") as source:
        parser.read_file(source)

    return parser["fan"]


def threshold_c(controls: SectionProxy) -> float:
    """Read the effective setpoint from local storage or the initial site configuration.

    Args:
        controls: The site's local fan controls.

    Returns:
        Effective threshold in degrees Celsius.

    Raises:
        OSError: The saved threshold cannot be read.
        KeyError: The initial site configuration lacks its threshold.
        ValueError: The stored value is invalid or outside the supported range.
    """  # ruff: ignore[docstring-extraneous-exception] -- Input errors propagate.
    try:
        value = THRESHOLD_FILE.read_text(encoding="ascii")
    except FileNotFoundError:
        value = controls["threshold_c"]

    threshold = float(value)
    if not MIN_THRESHOLD_C <= threshold <= MAX_THRESHOLD_C:
        raise ValueError("Fan threshold must be between 20 and 100 degrees Celsius")

    return threshold


def requested_state(*, current: bool, elapsed: float) -> tuple[bool, str]:
    """Calculate the next output from fresh local inputs.

    Args:
        current: Current logical fan state.
        elapsed: Monotonic seconds since the last output transition.

    Returns:
        The requested fan state and a bounded reason for journal diagnostics.
    """
    try:
        temperature = int(THERMAL.read_text(encoding="ascii")) / 1000
        controls = settings("controls.ini")
        threshold = threshold_c(controls)
        mode = controls["mode"]
        if not 0 < temperature <= MAX_SENSOR_C or mode not in {"auto", "on", "off"}:
            return True, "input_unavailable"
    except (OSError, ValueError, TypeError, KeyError, ConfigError):
        return True, "input_unavailable"

    if temperature >= EMERGENCY_C:
        return True, "thermal_ceiling"

    demand = mode == "on" or (mode == "auto" and temperature > threshold)
    reason = mode
    if current and not demand and temperature >= RECOVER_C:
        demand, reason = True, "thermal_recovery"
    elif demand != current and elapsed < DWELL_SECONDS:
        demand, reason = current, "dwell"

    return demand, reason


def main() -> None:
    """Claim the configured fan output and run local control until the service stops.

    Raises:
        OSError: The hardware configuration cannot be read.
        ConfigError: The hardware configuration is malformed.
        KeyError: A mandatory hardware setting is missing.
        ValueError: A hardware setting is invalid.
        RuntimeError: The GPIO device cannot be driven.
    """  # ruff: ignore[docstring-extraneous-exception] -- GPIO and configuration errors propagate.
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    hardware = settings("hardware.ini")
    pin = int(hardware["bcm_pin"])
    if not 0 <= pin <= MAX_HEADER_BCM:
        raise ValueError("Select a confirmed BCM header pin from 0 to 27")

    active_high = hardware.getboolean("active_high")
    if active_high is None:
        raise ValueError("Set active_high in hardware.ini")

    stopping = Event()
    signal.signal(signal.SIGTERM, lambda _signum, _frame: stopping.set())

    GPIO.setmode(GPIO.BCM)
    GPIO.setup(pin, GPIO.OUT, initial=int(active_high))
    current = True
    changed = time.monotonic()
    previous_reason = "startup"
    LOGGER.info("fan=on reason=startup")

    try:
        while not stopping.is_set():
            target, reason = requested_state(
                current=current,
                elapsed=time.monotonic() - changed,
            )
            if target != current:
                GPIO.output(pin, int(target == active_high))
                changed = time.monotonic()

            if target != current or reason != previous_reason:
                LOGGER.info("fan=%s reason=%s", "on" if target else "off", reason)

            current, previous_reason = target, reason
            stopping.wait(POLL_SECONDS)
    finally:
        GPIO.output(pin, int(active_high))


if __name__ == "__main__":
    main()
