#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Explicit manual disposable-CI wrapper; Python/media always run as original user.
set -eu
if [ "$(id -u)" -eq 0 ]; then
    echo 'Run as the disposable CI user; wrapper elevates only namespace/tc setup.' >&2
    exit 2
fi
adp_trial_user=$(id -un)
adp_trial_revision=$(git rev-parse HEAD)
sudo unshare --net -- /bin/sh -eu -c '
    ip link set dev lo up
    # No external interface, default route, forwarding, resolver or public listener.
    runuser -u "$1" -- python3 -m streaming.experiment --no-games --output work/phase3-isolated-baseline --source-revision "$2"
    tc qdisc add dev lo root netem delay 25ms
    runuser -u "$1" -- python3 -m streaming.experiment --no-games --output work/phase3-isolated-delay --source-revision "$2"
' adp-isolated-trial "$adp_trial_user" "$adp_trial_revision"
