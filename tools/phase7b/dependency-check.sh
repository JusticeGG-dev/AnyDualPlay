#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
adp_ffmpeg=$(dpkg-query -W -f='${Version}' ffmpeg)
dpkg --compare-versions "$adp_ffmpeg" ge '7:7.1.5-0+deb13u1'
dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\n' > /evidence/packages.tsv
apt-cache policy ffmpeg libavcodec61 openssl libssl3t64 pulseaudio qt6-base-dev libsdl2-dev xvfb \
    > /evidence/package-origins.txt
ffmpeg -version > /evidence/ffmpeg-build.txt
for adp_pkg in ffmpeg openssl pulseaudio qt6-base-dev libsdl2-dev xvfb xauth; do
    printf '\n%s\n' "$adp_pkg"
    cat "/usr/share/doc/$adp_pkg/copyright"
done > /evidence/copyrights.txt
python3 -m streaming.experiment --source-revision "$1" --no-games --output /evidence/loopback
adp_build=$(mktemp -d)
cmake -S clients/shared -B "$adp_build" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$adp_build" --parallel 2
ctest --test-dir "$adp_build" --output-on-failure > /evidence/qt-sdk-tests.txt
QT_QPA_PLATFORM=offscreen SDL_AUDIODRIVER=dummy "$adp_build/anydualplay" --tv --self-test > /evidence/qt-smoke.json
