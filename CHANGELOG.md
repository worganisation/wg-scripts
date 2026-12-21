# CHANGELOG

<!-- version list -->

## v3.2.0 (2026-12-21)

### Features

- Archive inactive OctoPrint files on a nightly timer
  ([#460](https://github.com/worganisation/wg-scripts/pull/460),
  [`64f74a3`](https://github.com/worganisation/wg-scripts/commit/64f74a3e084d07bf109e0070b96cb061ec435fa7))

- Catch up a single Pi on the latest release
  ([#461](https://github.com/worganisation/wg-scripts/pull/461),
  [`fc28d85`](https://github.com/worganisation/wg-scripts/commit/fc28d853990b531d4db9e6b4fad21ead25d59290))


## v3.1.1 (2026-12-10)

### Bug Fixes

- Update GrowPi with the rest of the Telegraf fleet
  ([#457](https://github.com/worganisation/wg-scripts/pull/457),
  [`cd0543d`](https://github.com/worganisation/wg-scripts/commit/cd0543d7ecba888ae6b9332ffced42a3b0f76596))

### Chores

- Remove Pi Tailscale enrollment recipe
  ([#454](https://github.com/worganisation/wg-scripts/pull/454),
  [`732eea9`](https://github.com/worganisation/wg-scripts/commit/732eea92ff182096d80d1778d17361318d4dbb06))

- Sync shared configuration from github-config-files 0.14.7
  ([#458](https://github.com/worganisation/wg-scripts/pull/458),
  [`ed749d0`](https://github.com/worganisation/wg-scripts/commit/ed749d01cc4d9c22b4e868e88ea0ce261bde4da5))


## v3.1.0 (2026-12-04)

### Features

- **telegraf**: Report collector metadata on every Pi
  ([#456](https://github.com/worganisation/wg-scripts/pull/456),
  [`a385f7f`](https://github.com/worganisation/wg-scripts/commit/a385f7f0a9c8e48d2d394730f92078354b84ba23))


## v3.0.1 (2026-12-03)

### Bug Fixes

- Control the OctoPi CPU fan by temperature
  ([#453](https://github.com/worganisation/wg-scripts/pull/453),
  [`d205197`](https://github.com/worganisation/wg-scripts/commit/d2051977ed830d89ba381d8165e4e76b38a813ca))


## v3.0.0 (2026-12-03)

### Chores

- Sync shared configuration from github-config-files 0.14.6
  ([#449](https://github.com/worganisation/wg-scripts/pull/449),
  [`243cc3f`](https://github.com/worganisation/wg-scripts/commit/243cc3fd923792accb8ea0548bc2cac5e7711cd7))

### Features

- Refresh installed Pi fan services on deploy
  ([#452](https://github.com/worganisation/wg-scripts/pull/452),
  [`2d5683f`](https://github.com/worganisation/wg-scripts/commit/2d5683f053dac340448009b07e9c3bb1d0f30870))

- Retire the Pi Stats MQTT publisher ([#451](https://github.com/worganisation/wg-scripts/pull/451),
  [`6f9e23e`](https://github.com/worganisation/wg-scripts/commit/6f9e23e00beb2c5b70c7393a9e4089ebcb335369))

- **telegraf**: Report OctoPi collector start time and IP
  ([#450](https://github.com/worganisation/wg-scripts/pull/450),
  [`3ab5bfd`](https://github.com/worganisation/wg-scripts/commit/3ab5bfd28e6d45337a858276ec2b4d646c758f87))


## v2.8.0 (2026-12-01)

### Bug Fixes

- **deploy**: Record per-Pi release outcomes
  ([#446](https://github.com/worganisation/wg-scripts/pull/446),
  [`52d1502`](https://github.com/worganisation/wg-scripts/commit/52d15023e90329c422beb7d5ab73e0445ff9a0af))

### Chores

- **sync**: Pin github-config-files workflows to 0.14.5
  ([#447](https://github.com/worganisation/wg-scripts/pull/447),
  [`5139908`](https://github.com/worganisation/wg-scripts/commit/513990892341d0545d38aae27b9bc096aa13bf0e))

### Features

- Report the installed wg-scripts version through Telegraf
  ([#448](https://github.com/worganisation/wg-scripts/pull/448),
  [`cd25082`](https://github.com/worganisation/wg-scripts/commit/cd250823b23d2fe41c6899aa23e0c35a484c7366))


## v2.7.0 (2026-11-30)

### Bug Fixes

- Handle missing network rates in MQTT discovery
  ([#429](https://github.com/worganisation/wg-scripts/pull/429),
  [`1c25af1`](https://github.com/worganisation/wg-scripts/commit/1c25af158aacceb87bb69608dfec036952bc78de))

- Refresh active user services on release deployment
  ([#444](https://github.com/worganisation/wg-scripts/pull/444),
  [`441b4ee`](https://github.com/worganisation/wg-scripts/commit/441b4ee3666ca7e1bd2d900834c9b474a2bd12a5))

### Chores

- Standardise semantic-release defaults
  ([#423](https://github.com/worganisation/wg-scripts/pull/423),
  [`87d2e95`](https://github.com/worganisation/wg-scripts/commit/87d2e953b42733789cc9b4a351c61e990f122151))

- **deps**: Bump certifi from 2026.6.17 to 2026.10.19
  ([#424](https://github.com/worganisation/wg-scripts/pull/424),
  [`e273567`](https://github.com/worganisation/wg-scripts/commit/e273567e415e9e63cceb70df75c93bdbd42eba6f))

- **deps**: Bump urllib3 from 2.7.0 to 2.8.0
  ([#421](https://github.com/worganisation/wg-scripts/pull/421),
  [`2cc4199`](https://github.com/worganisation/wg-scripts/commit/2cc4199c55219b020f4367d886f8d5efdfa856cc))

- **sync**: Pin github-config-files workflows to 0.14.4
  ([#439](https://github.com/worganisation/wg-scripts/pull/439),
  [`d39246b`](https://github.com/worganisation/wg-scripts/commit/d39246bcab3344357c1f8997378c116843a5f5d7))

### Continuous Integration

- 🤖 `prek autoupdate` ([#410](https://github.com/worganisation/wg-scripts/pull/410),
  [`f907769`](https://github.com/worganisation/wg-scripts/commit/f90776915722297ec07160988e0c9d57dd611e7a))

### Documentation

- Explain shared Pi writer enrollment and rotation
  ([#441](https://github.com/worganisation/wg-scripts/pull/441),
  [`bb9802d`](https://github.com/worganisation/wg-scripts/commit/bb9802dc4b95906d62ad1af7db37958e9ed0d743))

- Record the manual release policy ([#419](https://github.com/worganisation/wg-scripts/pull/419),
  [`8b5ac39`](https://github.com/worganisation/wg-scripts/commit/8b5ac39fb245aeb49ed2acc4e66bc419fe4eb41a))

### Features

- Advertise DHT22 sensors through MQTT discovery
  ([#442](https://github.com/worganisation/wg-scripts/pull/442),
  [`08b2d9e`](https://github.com/worganisation/wg-scripts/commit/08b2d9ee7076bbab4a85a56b869e3dbc6748ea8c))

- Deploy stable releases to OctoPi ([#443](https://github.com/worganisation/wg-scripts/pull/443),
  [`ebc4024`](https://github.com/worganisation/wg-scripts/commit/ebc4024e95e85fd3b1c906cb864ecb6a1883b8ca))

- **pi**: Control CPU cooling locally during telemetry outages
  ([#436](https://github.com/worganisation/wg-scripts/pull/436),
  [`b5374e7`](https://github.com/worganisation/wg-scripts/commit/b5374e757eab68f72eb12004e9ff7a3caa23eeee))


## v2.6.0 (2026-11-29)

### Features

- Send Raspberry Pi host metrics directly to InfluxDB with a per-host Telegraf service. [Telemetry changes](https://github.com/worganisation/wg-scripts/pull/437)

## v2.5.0 (2026-11-19)

### Bug Fixes

- **ci**: Align manual releases and LAN deployments
  ([#422](https://github.com/worganisation/wg-scripts/pull/422),
  [`b71a7e7`](https://github.com/worganisation/wg-scripts/commit/b71a7e7cc28dd02ed12d57bb6bf0088893e96a0b))

### Chores

- **deps**: Configure Renovate updates
  ([#418](https://github.com/worganisation/wg-scripts/pull/418),
  [`56e8c71`](https://github.com/worganisation/wg-scripts/commit/56e8c71170e884bf8d47d58fa9170e3c79496640))

### Features

- Expose Pi Wi-Fi signal strength in Home Assistant
  ([#427](https://github.com/worganisation/wg-scripts/pull/427),
  [`13a1456`](https://github.com/worganisation/wg-scripts/commit/13a14567ad2130dd9d641c6f80b3a9430a3bb3b6))


## v2.4.2 (2026-08-11)

### Bug Fixes

- **pi_stats**: Publish mount health attributes and valid icon
  ([#408](https://github.com/worgarside/wg-scripts/pull/408),
  [`3e4c0e1`](https://github.com/worgarside/wg-scripts/commit/3e4c0e14859efd0460c648adeb78314a1c0ed80e))

### Continuous Integration

- 🤖 `prek autoupdate` ([#409](https://github.com/worgarside/wg-scripts/pull/409),
  [`06694b7`](https://github.com/worgarside/wg-scripts/commit/06694b7a1c433e2892f8749e75a345f64621654b))

### Refactoring

- Switch to prek config ([#407](https://github.com/worgarside/wg-scripts/pull/407),
  [`dacb587`](https://github.com/worgarside/wg-scripts/commit/dacb587f138bf9d17cda629d8141c205312f147e))


## v2.4.1 (2026-08-10)

### Chores

- **sync**: Pin github-config-files workflows to 0.5.3
  ([#405](https://github.com/worgarside/wg-scripts/pull/405),
  [`9f46a86`](https://github.com/worgarside/wg-scripts/commit/9f46a86684894eb087c6e7d934df20d18a7e8673))

### Continuous Integration

- Streamline deployment workflows
  ([`35985a9`](https://github.com/worgarside/wg-scripts/commit/35985a935d5148810ff3dd1b435081c1a88ec1f5))

- Update release GitHub token and committer details
  ([`54ff3a7`](https://github.com/worgarside/wg-scripts/commit/54ff3a711488b83139569d80e7c53412a7020076))


## v2.4.0 (2026-08-10)

### Chores

- **sync**: Pin github-config-files workflows to 0.4.0
  ([#403](https://github.com/worgarside/wg-scripts/pull/403),
  [`a6adb44`](https://github.com/worgarside/wg-scripts/commit/a6adb44a54ae1b7ad8f58526b6206d36df9cc22a))

### Features

- **mount_health**: Add explicit mount checks for enhanced monitoring
  ([#404](https://github.com/worgarside/wg-scripts/pull/404),
  [`c2261d4`](https://github.com/worgarside/wg-scripts/commit/c2261d477d969348ad4805b44165296012ae7731))


## v2.3.1 (2026-08-08)

### Bug Fixes

- Restart pi stats after mqtt disconnect ([#402](https://github.com/worgarside/wg-scripts/pull/402),
  [`a653de2`](https://github.com/worgarside/wg-scripts/commit/a653de27c138be4469fdf39030d83cc16a76519d))

### Chores

- Pin GitHub Actions to latest release SHAs
  ([#400](https://github.com/worgarside/wg-scripts/pull/400),
  [`fbf495e`](https://github.com/worgarside/wg-scripts/commit/fbf495ef98158aa0f47beb1a9e65d1dd1fde8de5))


## v2.3.0 (2026-07-22)

### Features

- Expand system health monitoring ([#398](https://github.com/worgarside/wg-scripts/pull/398),
  [`5b96923`](https://github.com/worgarside/wg-scripts/commit/5b9692375b07ebb176ba7c6d7000e13da7362bdf))


## v2.2.0 (2026-07-21)

### Features

- Add SMART disk monitoring with sudo setup
  ([#396](https://github.com/worgarside/wg-scripts/pull/396),
  [`dfc9442`](https://github.com/worgarside/wg-scripts/commit/dfc9442fedd97d9997b0b9e9654676065e33736e))


## v2.1.4 (2026-07-21)

### Continuous Integration

- Update PATH for seamless CI deploy
  ([`cd44c4f`](https://github.com/worgarside/wg-scripts/commit/cd44c4faa07b065629145727a4b0d2d68d1cb93e))


## v2.1.3 (2026-07-20)

### Continuous Integration

- Improve deploy workflow with user handling
  ([`2f35272`](https://github.com/worgarside/wg-scripts/commit/2f3527282a680668fe796d78d4a8b3a926e18c05))


## v2.1.2 (2026-07-20)

### Continuous Integration

- Enhance deploy workflow with Tailscale tag support
  ([`9b69877`](https://github.com/worgarside/wg-scripts/commit/9b698774f8237b6ce3d25430352f9a6bc5803e46))


## v2.1.1 (2026-07-20)

### Continuous Integration

- Update OAuth ID source from secrets to vars
  ([`28aff06`](https://github.com/worgarside/wg-scripts/commit/28aff06247ed42231d9e8fa432e8fbeb024ccc29))


## v2.1.0 (2026-07-20)

### Continuous Integration

- Switch to deploy key for secure releases
  ([`1e7bde6`](https://github.com/worgarside/wg-scripts/commit/1e7bde681769b3d3fb910babbad4511c7ab9749c))

- Update semantic release committer details
  ([`8d592c7`](https://github.com/worgarside/wg-scripts/commit/8d592c7b4c1ed8ffacb4fae92544a0e938f05331))

- Update ssh command for runner compatibility
  ([`ca00f44`](https://github.com/worgarside/wg-scripts/commit/ca00f4449baecfc0d12fad03fadd570df66bf078))

### Features

- Add Pi 5 pwmfan RPM and PWM monitoring ([#388](https://github.com/worgarside/wg-scripts/pull/388),
  [`01c5b8b`](https://github.com/worgarside/wg-scripts/commit/01c5b8b8be212361cecc6a59a2adf979775dd30b))

- Automate deployments to target devices ([#389](https://github.com/worgarside/wg-scripts/pull/389),
  [`4ca24f0`](https://github.com/worgarside/wg-scripts/commit/4ca24f0a271b2ac0f4c327b5c87e74d9c9de78a5))

- Simplify and automate Pi setup
  ([`f1e55be`](https://github.com/worgarside/wg-scripts/commit/f1e55beda388b6594180381495622e3a2addd229))


## v2.0.2 (2026-07-19)

### Bug Fixes

- Just update
  ([`9bf4400`](https://github.com/worgarside/wg-scripts/commit/9bf4400ce82bfb45ba78036cc9085a05da129608))

### Continuous Integration

- Update release invoke to be multi-option
  ([`1213d7d`](https://github.com/worgarside/wg-scripts/commit/1213d7db4ce0c855b7bb6ed27b6d0c9f04877442))


## v2.0.1 (2026-07-19)

### Refactoring

- Round system load averages to 2 decimals
  ([#387](https://github.com/worgarside/wg-scripts/pull/387),
  [`db9935c`](https://github.com/worgarside/wg-scripts/commit/db9935c6c5d5b1db0d0057917861e8f6b6ff32fd))


## v2.0.0 (2026-07-19)

### Continuous Integration

- Remove extra prek call
  ([`3eb09f2`](https://github.com/worgarside/wg-scripts/commit/3eb09f22c500e67fc6ee5ef226a4faf394f65ca1))

### Features

- Add configurable disk usage reporting ([#383](https://github.com/worgarside/wg-scripts/pull/383),
  [`a69d958`](https://github.com/worgarside/wg-scripts/commit/a69d95881b7f8db477625686cd4b806646e0e5c9))

- Add templates for service units setup ([#386](https://github.com/worgarside/wg-scripts/pull/386),
  [`146efc8`](https://github.com/worgarside/wg-scripts/commit/146efc8c20a3438a05014498ead32068d9329aff))

- Add wg_scripts_version to pi_stats ([#385](https://github.com/worgarside/wg-scripts/pull/385),
  [`495a333`](https://github.com/worgarside/wg-scripts/commit/495a3339a2dc8227034701261950dd8ee6674a6f))

- Integrate MQTT discovery in pi_stats ([#384](https://github.com/worgarside/wg-scripts/pull/384),
  [`6b388b1`](https://github.com/worgarside/wg-scripts/commit/6b388b15b09fd2960b015a14aace33c03e557fd0))

### Refactoring

- Update project config and workflows ([#382](https://github.com/worgarside/wg-scripts/pull/382),
  [`29bffa4`](https://github.com/worgarside/wg-scripts/commit/29bffa4f84c83fd29e8354efa92c941c1a188d66))
