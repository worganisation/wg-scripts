# Raspberry Pi host metrics

One Telegraf process on each enrolled Pi writes samples directly to the private CT111 InfluxDB v2 API, in organization `worganisation` and bucket `pi-hosts`. The agent sets the stable lowercase short host name and timestamps each observation before buffering. It collects every minute and buffers up to 1,000 metrics in memory while the database is unavailable. Process restarts or a full buffer can leave a gap. The enrolled Pis share a token with **write only** on this bucket. InfluxDB scopes permissions by bucket, so it trusts an enrolled writer to supply its own host tag.

| Measurement | Fields and tags used by consumers |
| --- | --- |
| `system`, `cpu`, `mem`, `swap` | `uptime` in seconds and `load1/5/15`, `usage_idle` and `usage_iowait` for `cpu=cpu-total`, memory and swap `used_percent`. Uptime point time is the heartbeat. |
| `disk`, `net`, `pi_link`, `wireless` | Capacity and free space on the selected mounted `path`. Network counters by physical `interface`, link `up` and Wi-Fi `level` in dBm where the driver reports it. Compute traffic rates from non-negative counter differences. |
| `pi_hardware`, `pi_packages` | `temperature_c`, `frequency_mhz`, `throttling_active`, `throttling_occurred`, `undervoltage_active`, `undervoltage_occurred`, raw flags, `fan_speed_rpm`, `fan_pwm_percent` and `reboot_required`. The `*_occurred` flags report events since boot. Pending package count comes from the local apt cache every six hours. Unavailable hardware fields are omitted. |
| `internal_write` | `buffer_size`, `metrics_dropped` and `write_errors` for the collector's InfluxDB output. Use heartbeat freshness to detect a live write outage and these fields to investigate after writes resume. |
| `pi_mount` | `mount` tag, boolean `healthy` and the first failing `reason` or `ok`. VaultPi checks exact mountpoint, source identity, read/write state and required child directories using Linux mountinfo. |
| `smart_device`, `smart_attribute` | Every five minutes on VaultPi, `health_ok`, `temp_c` and supported wear readings by `device`. ATA reallocated and pending sector counts use `raw_value` for attribute IDs 5 and 197. NVMe wear uses `percentage_used`. Sleeping disks can omit a sample. |

## Enroll a Pi

1. Install a Telegraf build compatible with the Pi's actual OS and CPU architecture and providing the configured inputs. The configuration targets Telegraf 1.40.1. Check `dpkg --print-architecture`, `telegraf --version` and the available plugins on the Pi. The standalone installer needs Bash, systemd, the package's `telegraf` user and system Python 3.9+. It works independently of uv and the application's Python 3.14 environment. Check the vendor's packaged `telegraf.service` before enabling the dedicated unit. Leave only the intended agent collecting these measurements. [Install Telegraf](https://docs.influxdata.com/telegraf/v1/install/).
2. Retrieve the current `InfluxDB pi-hosts shared writer` credential from Bitwarden. On the Pi, select `iot` for `10.0.0.111` or `main` for `192.168.68.231`, whichever CT111 interface is on its trusted local network. Verify its `/health` endpoint on port 8086 from that Pi. The deployment uses private HTTP; a bearer token is observable by a party able to intercept that LAN connection. Use the private path only.
3. Create the protected credential with the following commands. In the private editor enter one line, `PI_INFLUX_TOKEN=<shared writer token>`. Keep the value out of command arguments and repository files.

   ```fish
   sudo install -d -m 0755 /etc/wg-pi-telegraf
   sudo touch /etc/wg-pi-telegraf/writer.env
   sudo chmod 0600 /etc/wg-pi-telegraf/writer.env
   sudoedit /etc/wg-pi-telegraf/writer.env
   ```

4. On VaultPi install `smartmontools`. Compare the configured SATA transports and NVMe device in `vaultpi-smart.conf` with the attached disks. The role grants Telegraf the three exact read-only smartctl invocations. ATA disks behind SAT USB bridges are addressed explicitly. Check `/etc/wg-pi-telegraf/mounts.json` against the expected mount sources and directories before relying on alerts. You may set this file before installing. The installer seeds VaultPi's checked-in defaults only when it is absent and preserves the owner's checks on subsequent installs. The `telegraf` user needs directory traversal to inspect the listed children and read access to the Pi firmware device for throttle flags (normally the `video` group).
5. From a reviewed release checkout, run `sudo deployment/pi-telegraf/install iot` or select `main`. A second argument can set the existing canonical host ID when the operating system has a different name. Keep that ID stable across restarts and releases. The installer prepares files and reloads systemd. Choose the activation time with `sudo systemctl enable --now wg-pi-telegraf.service`.

## Check the first samples and complete cutover

In Grafana Explore use the scoped Pi InfluxDB reader. Replace `vaultpi` with the enrolled host.

```flux
from(bucket: "pi-hosts")
    |> range(start: -10m)
    |> filter(fn: (r) => r.host == "vaultpi" and r._measurement == "system" and r._field == "uptime")
    |> last()
```

Compare the point time and uptime with the Pi. Check `100 - usage_idle` against host CPU use, compare the thermal reading with local sysfs, and check any current throttling or SMART references against the device. On VaultPi expect both mount IDs and a fresh result for each awake drive. Compare the reported mount status with `findmnt` and the required directories. A typed false mount sample, a missing drive metric and an absent host heartbeat require different operator checks. Inspect `journalctl -u wg-pi-telegraf.service` for collection or write errors. A valid direct write and fresh points establish InfluxDB routing and authorization.

On the [release deployment hosts](../../README.md), the deploy recipe refreshes the dedicated unit only on enrolled hosts and restarts it if active. For other Pis, run the standalone installer again from the reviewed revision and use `sudo systemctl try-restart wg-pi-telegraf.service`.

To remove a Pi, run `sudo systemctl disable --now wg-pi-telegraf.service`, remove `/etc/systemd/system/wg-pi-telegraf.service` and `/etc/wg-pi-telegraf/writer.env`. Reload systemd with `sudo systemctl daemon-reload`.

To rotate the shared writer, issue a replacement with write access to the individual `pi-hosts` bucket and update the Bitwarden item. Update the protected credential file on each remaining Pi and run `sudo systemctl restart wg-pi-telegraf.service` so Telegraf loads it. Confirm each host has an InfluxDB uptime sample timestamped after its restart before revoking the old writer.

## Retire an existing Pi Stats service

1. Verify fresh uptime and hardware readings from that Pi in InfluxDB. Check that the live dashboards and alerts use those readings. On OctoPi and CRTPi, complete the [local CPU fan handoff](../pi-cpu-fan/README.md) before retiring the publisher.
2. Inspect `systemctl show pi_stats.service -p LoadState -p FragmentPath -p UnitFileState -p ActiveState` and repeat with `systemctl --user show` from the service owner's login. Retire each installed unit, including disabled units.
3. Run `sudo systemctl disable --now pi_stats.service` for a system unit or `systemctl --user disable --now pi_stats.service` as the user that owns the unit. Remove the file at the reported `FragmentPath` and run `sudo systemctl daemon-reload` or `systemctl --user daemon-reload` in the same manager. Verify both scopes report `LoadState=not-found` and `ActiveState=inactive` before upgrading. This also keeps a rollback to an older tag from picking up an installed Pi Stats unit.
4. Remove `/etc/sudoers.d/pi_stats-smartctl` if the Pi Stats SMART setup installed it. Telegraf uses its own narrowly scoped SMART permissions.

After the host’s consumers switch, use an authorized MQTT client on the [managed broker](https://github.com/worganisation/infrastructure/blob/main/docs/mqtt-broker.md) to publish an empty retained message to `homeassistant/device/<hostname>_pi_stats/config`. Keep the host's broker account and other MQTT services wherever they still have consumers.
