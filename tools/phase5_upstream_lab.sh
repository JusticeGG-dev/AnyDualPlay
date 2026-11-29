#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
sun=sunshine_2026.914.233613
moon=Moonlight-6.2.0
curl -fsSL --proto '=https' --proto-redir '=https' --max-time 90 \
    'https://github.com/LizardByte/Sunshine/releases/download/v2026.914.233613/Sunshine_2026.914.233613_x86_64.AppImage' \
    -o "$stage/$sun"
curl -fsSL --proto '=https' --proto-redir '=https' --max-time 90 \
    'https://github.com/moonlight-stream/moonlight-qt/releases/download/v6.2.0/Moonlight-6.2.0-x86_64.AppImage' \
    -o "$stage/$moon"
(
    cd "$stage"
    sha256sum -c <<EOF
6f80297a853bcf8cda114ff131b5c0a8c9a4d96a2a9c3dee1f04c39c54206846  $sun
787b0dcbd42ae90620e76fb8d77d7c441ba6473a91c2d7fc3a0fc2466f992437  $moon
EOF
    chmod 700 "$sun" "$moon"
    "./$sun" --appimage-extract >/dev/null
    mv squashfs-root sunshine
    "./$moon" --appimage-extract >/dev/null
    mv squashfs-root moonlight
)

# All upstream processes run as the invoking user within a new loopback-only
# network namespace. No port forwarding, device grants or container daemon.
sudo unshare --net -- sh -eu -c '
    ip link set lo up
    exec setpriv --reuid="$1" --regid="$2" --init-groups --no-new-privs python3 -m streaming.phase5_upstreams \
        --sunshine "$3/sunshine/AppRun" --moonlight "$3/moonlight/AppRun" \
        --output "$4" --source-revision "$5"
' sh "$(id -u)" "$(id -g)" "$stage" "$1" "$(git rev-parse HEAD)"
