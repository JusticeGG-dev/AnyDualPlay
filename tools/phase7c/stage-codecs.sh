#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run only on the owned disposable x86-64 CI host.
set -eu
[ "$(uname -m)" = x86_64 ] && [ -n "${GITHUB_ACTIONS:-}" ]
codec_root=/var/lib/anydualplay-phase7c-codecs
container=$(docker create adp-phase7c-codecs)
trap 'docker rm "$container" >/dev/null' EXIT
sudo mkdir -m 0755 "$codec_root"
docker export "$container" | sudo tar -x -C "$codec_root"
sudo chown root:root "$codec_root"
sudo chmod 0755 "$codec_root"
sudo tee "$codec_root/adp-ffmpeg" >/dev/null <<'WRAPPER'
#!/bin/sh
set -eu
root=/var/lib/anydualplay-phase7c-codecs
lib=$root/usr/lib/x86_64-linux-gnu
exec "$lib/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$lib:$lib/pulseaudio" "$root/usr/bin/ffmpeg" "$@"
WRAPPER
sudo chmod 0755 "$codec_root/adp-ffmpeg"
stat -c "%A %u %n" / /var /var/lib "$codec_root" "$codec_root/adp-ffmpeg"
"$codec_root/adp-ffmpeg" -version

lib="$codec_root/usr/lib/x86_64-linux-gnu"
"$lib/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$lib:$lib/pulseaudio" \
  --list "$codec_root/usr/bin/ffmpeg" > work/phase7c-codec-linkage.txt
if awk '/ => \// && $3 !~ /^\/var\/lib\/anydualplay-phase7c-codecs\// { print; outside=1 } END { exit !outside }' work/phase7c-codec-linkage.txt; then
  echo 'Selected FFmpeg resolved a shared library outside the staged Debian archive.' >&2
  exit 2
fi
