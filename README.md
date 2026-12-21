# wg-scripts

Raspberry Pi services for MQTT, GPIO, DHT22, and system stats.

## OctoPi print archive

The [OctoPi archive timer](deployment/octoprint-archive/) runs at 03:00 local time. It keeps local G-code for seven days when the **latest** print succeeded and 30 days otherwise, including files with no print history. Age starts at the later of upload and last print. A busy printer skips the run. The selected file stays in OctoPrint.

On OctoPi, save an OctoPrint application key for a user with status, file listing, upload and deletion permissions in `/home/worgarside/.config/octoprint-archive.key` as a single line readable only by `worgarside` (mode `0600`). From the deployed checkout at `/home/worgarside/wg-scripts`, preview the candidates before enabling the timer.

```fish
.venv/bin/python deployment/octoprint-archive/archive.py
```

Install the units on OctoPi only. Repeat the install and reload when the units change. The service runs the script from the deployed release with `--apply`.

```fish
sudo install -m 0644 deployment/octoprint-archive/octoprint-archive.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now octoprint-archive.timer
journalctl -u octoprint-archive.service
```

The script syncs each archive copy to disk and reads both the source and copy directly from storage to compare their SHA-256 digests. When OctoPrint has a recorded upload hash, the copy must match that hash too. OctoPrint moves the verified upload into the reserved `OctoPrintArchiveStaging` folder. The script then renames it into a private directory outside uploads on the same filesystem. It removes only that private file after checking its device, inode and SHA-256 against the original identity and archived bytes. Files live in `/home/worgarside/print-archive/YYYY/MM/` by last activity month in UTC, preserving subfolders. Archives remain on the same Pi indefinitely. Re-uploading a file restores its G-code without its print history.

If a copy fails verification or conflicts with an existing archive, the script keeps the original, logs the affected path and continues with the next file. Matching copies can be reused on retry. The service reports a failed run after processing the batch if any files failed. Check the journal for the counts and individual errors. A busy printer stops further archiving.

If an upload changes during the move or the service is interrupted, check the journal for the staging path and look for `.pending-*` directories under `/home/worgarside/print-archive/`. These locations are excluded from automatic archiving. Recover a retained file by uploading it under a fresh name to avoid replacing a newer upload.

## Development

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-groups
```

Install [prek](https://github.com/j178/prek) hooks:

```bash
uv tool install prek
prek install
```

Common just recipes:

```bash
just setup              # sync all dependency groups
just run mqtt_gpio      # run a service locally
just sync               # runtime deps only (Pi deploy)
just update             # switch to main, ff-only pull, sync, restart
just deploy 1.3.1          # dirty-check, checkout tag/branch (detached), sync, restart
just deploy feature/smart  # same for a remote branch tip
just setup-deploy-key FILE_OR_LINE  # install CI deploy SSH public key
```

Linting and typechecking are enforced via prek (ruff + basedpyright). Commits
should follow [Conventional Commits](https://www.conventionalcommits.org/);
releases are cut by python-semantic-release on `main`.

## Auto-deploy on release

Manually dispatch Semantic Release on `main` to publish a version. Stable published releases trigger the CC self-hosted Linux runner to deploy that tag over direct LAN SSH. The [deployment script](.github/scripts/deploy-pis.sh) targets `worgarside@10.0.0.50` (OctoPi), `pi@10.0.0.51` (MtrxPi), `worgarside@10.0.0.53` (GrowPi), `worgarside@10.0.0.241` (VaultPi), and `worgarside@10.0.0.52` (VSMPPi). Infrastructure owns the runner's TCP 22 allowlist.

The runner invokes `just deploy <tag>` in `/home/<user>/wg-scripts`. The GitHub job summary and Slack release thread list which Pis deployed and the reason for each failure. The job fails if no host succeeds. Re-run the original release deployment to retry that tag across the fleet. Publish a reviewed revert release for a source rollback. Deployments serialize across releases so two tags cannot update the Pis concurrently.

Before publishing a release without `pi_stats.service`, complete the [consumer handoff and unit retirement](deployment/pi-telegraf/README.md#retire-an-existing-pi-stats-service) on every deployment target that has the publisher installed. Apply the same procedure before a manual upgrade, including when bringing an offline Pi back into service.

### Catch up one Pi

1. Bring the Pi online and confirm its [SSH setup](#one-time-pi-setup) and [Telegraf enrollment](deployment/pi-telegraf/README.md#enroll-a-pi). Verify fresh uptime and hardware metrics in InfluxDB, and complete the [Pi Stats retirement procedure](deployment/pi-telegraf/README.md#retire-an-existing-pi-stats-service) if either systemd scope has the legacy unit.
2. In GitHub Actions, open **Deploy Release**, choose **Run workflow** from `main`, enter the exact Pi name from the list above (for example, `VSMPPi`), and confirm the telemetry prerequisites. The run resolves the latest published stable release and uses the same deployment lock and LAN SSH configuration as fleet releases.
3. Check the run's job summary or `pi-deploy` artifact for the selected Pi's result. An unreachable Pi fails the run with its SSH diagnostic. Once the Pi is reachable, start a fresh catch-up run. After success, check that the Pi reports fresh uptime and the expected `wg_scripts.version` in InfluxDB.

### One-time Pi setup

Use a verified administrative SSH connection to install the deployment public key:

```fish
just setup-deploy-key ./wg-scripts-deploy.pub
```

`setup-deploy-key` accepts a public key file or key line. Each Pi must have the matching key and the repository at `/home/<user>/wg-scripts`, with `just`, `uv` and `git` available. GCF's `actions/lan-ssh` creates temporary credentials and a strict SSH configuration, then automatically removes them after the job.

### Actions settings

Use the `production-deploy` environment, or repository settings for private repositories on GitHub Free.

| Kind | Name | Notes |
| --- | --- | --- |
| Secret | `DEPLOY_SSH_PRIVATE_KEY` | Private half of the deployment public key installed on each Pi |
| Var | `DEPLOY_SSH_KNOWN_HOSTS` | Independently verified OpenSSH host-key entries for each deployment target |

Verify host keys through an existing trusted administrative connection before enrolling them. Keep vsmppi's verified key configured while it is powered off; deployment never discovers or automatically trusts new keys.

## Raspberry Pi telemetry

[Pi Telegraf enrollment](deployment/pi-telegraf/README.md) installs a direct writer to CT111. Home Assistant reads uptime and selected health metrics from InfluxDB. Grafana shows per-host usage, network and hardware trends.
