#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run only on the owned disposable x86-64 CI host.
set -eu
[ "$(uname -m)" = x86_64 ] && [ -n "${GITHUB_ACTIONS:-}" ]
codec_root=/opt/anydualplay-phase7c-codecs
container=$(docker create adp-phase7c-codecs)
trap 'docker rm "$container" >/dev/null' EXIT
sudo mkdir -m 0755 "$codec_root"
docker export "$container" | sudo tar -x -C "$codec_root"
sudo tee "$codec_root/adp-ffmpeg" >/dev/null <<'WRAPPER'
#!/bin/sh
set -eu
root=/opt/anydualplay-phase7c-codecs
lib=$root/usr/lib/x86_64-linux-gnu
exec "$lib/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$lib" "$root/usr/bin/ffmpeg" "$@"
WRAPPER
sudo chmod 0755 "$codec_root/adp-ffmpeg"
"$codec_root/adp-ffmpeg" -version
