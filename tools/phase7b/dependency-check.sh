#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
adp_ffmpeg=$(dpkg-query -W -f='${Version}' ffmpeg)
dpkg --compare-versions "$adp_ffmpeg" ge '7:7.1.5-0+deb13u1'
dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\n' > /evidence/packages.tsv
apt-cache policy ffmpeg libavcodec61 openssl libssl3t64 pulseaudio xvfb \
    > /evidence/package-origins.txt
ffmpeg -version > /evidence/ffmpeg-build.txt
for adp_pkg in ffmpeg openssl pulseaudio xvfb xauth; do
    printf '\n%s\n' "$adp_pkg"
    cat "/usr/share/doc/$adp_pkg/copyright"
done > /evidence/copyrights.txt
python3 -m streaming.experiment --source-revision "$1" --no-games --output /evidence/loopback
