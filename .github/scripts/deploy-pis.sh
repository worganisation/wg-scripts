#!/usr/bin/env bash
set -euo pipefail

# Map known SSH and deployment diagnostics to bounded, credential-free Slack text.
# Args: SSH exit status and the path to the current Pi's combined output.
# Prints the failure reason for this Pi.
failure_reason() {
    local status=$1 log=$2 recipe
    if grep -Fq 'No route to host' "$log"; then
        echo 'No route to host'
    elif grep -Fqi 'connection timed out' "$log"; then
        echo 'Connection timed out'
    elif grep -Fqi 'connection refused' "$log"; then
        echo 'Connection refused'
    elif grep -Eqi 'host key verification failed|remote host identification has changed' "$log"; then
        echo 'SSH host key verification failed'
    elif grep -Fqi 'Permission denied (publickey' "$log"; then
        echo 'SSH public key authentication failed'
    elif grep -Fq 'Working tree is dirty' "$log"; then
        echo 'The Pi has uncommitted changes'
    elif grep -Fq 'Unknown ref after fetch' "$log"; then
        echo 'The requested release was missing after git fetch'
    elif grep -Eq 'cd: .*wg-scripts: No such file or directory' "$log"; then
        echo 'The wg-scripts checkout is missing'
    elif grep -Fq 'just: command not found' "$log"; then
        echo 'The just command is missing'
    elif recipe=$(sed -nE "s/.*Recipe \`([A-Za-z0-9_-]+)\` failed .*exit code ([0-9]+).*/\1 (exit \2)/p" "$log") && [[ -n $recipe ]]; then
        printf 'Recipe %s\n' "${recipe%%$'\n'*}"
    elif [[ $status == 255 ]]; then
        echo 'SSH session failed (exit 255)'
    else
        printf 'Remote deployment command exited with status %s\n' "$status"
    fi
}

if ! [[ $TAG =~ ^[0-9]+(\.[0-9]+){2}(-[0-9A-Za-z.]+)?$ ]]; then
    echo '::error::Invalid release tag'
    exit 1
fi

ref=$TAG
targets=(
    'OctoPi worgarside 10.0.0.50'
    'MtrxPi pi 10.0.0.51'
    'GrowPi worgarside 10.0.0.53'
    'VaultPi worgarside 10.0.0.241'
    'VSMPPi worgarside 10.0.0.52'
)

if (($# > 1)); then
    echo '::error::Specify exactly one Pi for catch-up'
    exit 1
fi

if (($# == 1)); then
    selected_target=
    for target in "${targets[@]}"; do
        if [[ ${target%% *} == "$1" ]]; then
            selected_target=$target
            break
        fi
    done

    if [[ -z $selected_target ]]; then
        echo '::error::Choose a Pi by its exact name from the deployment inventory'
        exit 1
    fi

    targets=("$selected_target")
    ref="refs/tags/$TAG"
fi

mkdir -p "$(dirname "$RESULTS_FILE")"
log=$(mktemp)
trap 'rm -f "$log" "$RESULTS_FILE.tmp"' EXIT
: > "$RESULTS_FILE.tmp"
printf '## Deploy %s\n\n| Pi | Result |\n| --- | --- |\n' "$TAG" >> "$GITHUB_STEP_SUMMARY"
ok=0
total=0

for target in "${targets[@]}"; do
    read -r name user host <<< "$target"
    reason=
    echo "::group::Deploy ${TAG} → ${name}"
    if [[ $SSH_SETUP != success ]]; then
        reason='LAN SSH setup failed before deployment'
    elif ssh -n -F "$SSH_CONFIG" "${user}@${host}" \
        "bash -lc 'cd /home/${user}/wg-scripts && just deploy ${ref}'" > "$log" 2>&1; then
        cat "$log"
        ok=$((ok + 1))
    else
        status=$?
        cat "$log"
        reason=$(failure_reason "$status" "$log")
    fi

    if [[ -n $reason ]]; then
        echo "::warning::${name}: ${reason}"
    else
        echo "OK: ${name}"
    fi
    echo '::endgroup::'

    printf '%s\t%s\n' "$name" "${reason:-OK}" >> "$RESULTS_FILE.tmp"
    printf '| %s | %s |\n' "$name" "${reason:-OK}" >> "$GITHUB_STEP_SUMMARY"
    total=$((total + 1))
done

mv "$RESULTS_FILE.tmp" "$RESULTS_FILE"
printf '\nSucceeded: %d / %d\n\nFailed: %d / %d\n' "$ok" "$total" "$((total - ok))" "$total" >> "$GITHUB_STEP_SUMMARY"
if ((ok == 0)); then
    if (($# == 1)); then
        echo "::error::Deployment to ${name} failed: ${reason}"
    else
        echo "::error::All ${total} Pi deployments failed"
    fi
    exit 1
fi
