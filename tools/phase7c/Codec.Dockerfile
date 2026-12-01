# SPDX-License-Identifier: Apache-2.0
FROM debian:13-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && \
    dpkg --compare-versions "$(dpkg-query -W -f='${Version}' ffmpeg)" ge '7:7.1.5-0+deb13u1' && \
    dpkg-query -W -f='${binary:Package}\t${Version}\n' > /codec-packages.tsv && \
    apt-cache policy ffmpeg libavcodec61 libavformat61 > /codec-origins.txt && \
    rm -rf /var/lib/apt/lists/*
