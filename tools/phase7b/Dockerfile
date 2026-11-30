# SPDX-License-Identifier: Apache-2.0
FROM debian:13-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential ca-certificates cmake ffmpeg libx11-dev libxtst-dev libsdl2-dev ninja-build openssl \
      pulseaudio python3 qt6-base-dev xvfb xauth && \
    useradd --create-home --uid 20001 lab
WORKDIR /opt/anydualplay
COPY core core
COPY platforms platforms
COPY streaming streaming
COPY clients/shared clients/shared
COPY design/brand design/brand
COPY tools/phase7b/dependency-check.sh /opt/anydualplay/dependency-check.sh
USER lab
ENTRYPOINT ["/bin/sh", "/opt/anydualplay/dependency-check.sh"]
