# Shared native client SDK and desktop/TV application

Research / pre-alpha. One C++17/Qt 6 source tree, not nine separate applications.
The SDK target `AnyDualPlay::anydualplay_client` supplies TLS pairing, session-bound
input, bounded multipart parsing, native JPEG decode and real audio output. The
widget shell uses the approved brand assets/tokens and M006 states. TV mode adds
larger controls; SDL2 D-pad/A/B operates actual focus, activation and disconnect.
Physical controllers/TV devices are not validated by an SDL virtual device test.

## Build and install on disposable Ubuntu 24.04

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y cmake ninja-build qt6-base-dev libsdl2-dev
cmake -S clients/shared -B work/native-build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build work/native-build --parallel 2
ctest --test-dir work/native-build --output-on-failure
cmake --install work/native-build --prefix "$PWD/work/native-package"
work/native-package/bin/anydualplay
# Same app and SDK, TV navigation/layout:
work/native-package/bin/anydualplay --tv
```

Qt/SDL runtime dependencies must remain installed. This installs an experimental
binary and reusable SDK locally; it is not a signed universal installer or store
package. Windows/macOS build/smoke commands and exact dependency versions are in
CI. macOS build/UI smoke runs on GitHub Intel and Apple Silicon runners, not the owner's Mac. Actual media on Mac devices remains unvalidated.
Optional SDL2 source fallback is pinned by archive SHA256, not a floating branch.

Configure a loopback HTTPS host address, choose its trusted certificate supplied
out of band, choose an actual audio output and enter the host's one-use approval
code. Pairing starts a bounded live lab stream. Input is off before authorization
and after disconnect/revoke. Disconnect retains the local grant for reconnect;
End access requires confirmation and calls the host's real revocation endpoint.
Codes are cleared from the field and never stored in command-line arguments or
logs. The shell does not expose nonfunctional Moonlight/Wolf choices or advertise
unavailable quality/hardware settings.

For a complete real host/client CI replay (needs the media/X11 packages listed in
the Phase 3 protocol), use a new evidence directory on disposable Linux:

```sh
python3 -m streaming.native_client_trial --binary work/native-build/anydualplay --output work/native-new --source-revision "$(git rev-parse HEAD)"
```

To use the app interactively on an authorized Linux desktop, run the bounded
host in another terminal (same media tools; no public service):

```sh
python3 -m streaming.local_host --duration 120
# Type: approve alpha  (or approve beta)
# Copy the printed URL/certificate and one-use code into the native app.
# Type: revoke alpha  or quit to end it. Never save/share the credential output.
```

On a disposable Linux lab, pass `--sessions 3` or `--sessions 4` to start
more owned sessions. The local console prints the available approval and
revocation commands. The [Phase 5 report](../../docs/phase-5/report.md) records
the concurrent loopback evidence and its client scope.

The normal GUI requests consecutive bounded media segments until disconnect,
revocation or grant expiry; the evidence replay intentionally uses two bounded
rounds to verify reconnect and the real confirmation/cancel/revoke flow.

The replay creates its own private host displays, separate GUI display and private
PulseAudio daemon/sinks. Native clients render host video, play received PCM into
separate outputs, send input and exercise reconnect/revoke. Monitor captures verify
the expected tone; physical speakers, A/V sync and audio quality remain untested.
It does not use ambient microphones, consoles, the important Debian host or a Mac VM.
Media remains 320×200; making the UI larger is not a stream-resolution increase.

[Architecture/reuse decision](../../research/phase-4-client-stack.md). Qt, SDL and
installer dependencies retain their original terms; production redistribution,
hardware decode, platform packaging and all v0.1 gates remain subject to acceptance.
