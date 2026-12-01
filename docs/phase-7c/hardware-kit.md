# Phase 7C hardware qualification kit

Research / pre-alpha. Use the exact source revision referenced in the review
and record it with the result. The kit is for a trusted operator on an explicit
private route. Use an expendable Linux machine with cgroup v2 and written device
and network scope. Keep personal sessions, important hosts and consoles outside
the test environment. See the [original physical protocol](../phase-7a/hardware-protocol.md)
and [release criteria](../phase-2/gates.json).

## Inventory and stop conditions

1. Set aside the owned Linux host, two authorized Qt clients and the test media
   outputs. Agree the owner, role, topology, test interval and the actual thermal,
   power, device-error and routing-slip stop thresholds. Keep the network private.
2. Run the read-only inventory as the intended client or operator. `--desktop`
   explicitly permits querying the current X11 and PulseAudio context.
   Inventory reports registrations and permissions. Confirm actual device model,
   build, assignment and results separately.
3. On the host, run the preflight with the selected root-controlled executable.
   The 720p experimental profile admits two workers with a CPU quota of 150% of
   one CPU and 768 MiB per worker, plus the existing host reserve. Prepare an
   X11/PulseAudio host, OpenSSL, Xauth, a C compiler and X11/XTest headers. Build
   the existing shared Qt SDK as described in the [client README](../../clients/shared/README.md).
   Use a reviewed, currently maintained distro FFmpeg with H.264 and AAC.
   A known package version alone cannot establish decoder security. The plain
   Ubuntu Noble FFmpeg build from the older lab is outside the maintained
   codec case. Use the same reviewed executable for preflight and operation.

```sh
python3 -m platforms.linux.host.diagnostics --desktop > device-inventory.json
python3 -m platforms.linux.host.diagnostics --require-integrated \
  --ffmpeg /usr/bin/ffmpeg > host-preflight.json
```

A preflight exit of 2 identifies a blocker. No tool turns availability into a
hardware claim or changes device permissions. Leave host restrictions in place.

## Host and clients

Start the owned lab from a reviewed root-controlled checkout. Choose a new
private state directory for the qualification. Use the same directory for an
authorized recovery rehearsal. The media worker listens only on 127.0.0.1 and
routes the animated project-owned fixture over a bounded H.264/AAC stream.

```sh
sudo python3 -m platforms.linux.host.integrated --sessions 2 \
  --save-directory /var/lib/anydualplay-qualification \
  --ffmpeg /usr/bin/ffmpeg

/path/to/anydualplay --h264-ffmpeg /usr/bin/ffmpeg
```

In the operator console, use `endpoint 1` and `certificate 1` to obtain the
numeric loopback endpoint and the **public** certificate. Repeat for slot 2.
Verify each certificate fingerprint out of band before entering a one-use
`approve 1` or `approve 2` code. Use the existing Qt client fields for URL,
certificate and code. Use the SDK's existing input, disconnect, reconnect and
revocation controls. A different FFmpeg path requires restarting the client
with the intended absolute path. Omit the codec arguments on both sides for
the inherited MJPEG/PCM path.

For separate authorized machines, use the [private connection procedure](private-connection.md).
Do not distribute approval codes or private material in test submissions.

## Measure and classify

- Capture exact revision, distro/kernel, codec executable/version, signed
  package origin, authorized device inventory, display refresh, audio routes,
  route type, duration, concurrent slots, condition and stop thresholds.
- Record each cold start separately. Verify input and visible motion in both
  sessions, distinct signals, peer continuity, reconnect, and targeted
  revocation. Test negative authorization and transport only inside the agreed
  private environment. Report every start failure with its named stage.
- For software output, capture decoded dimensions, frames, decoded frame span,
  request-to-first-frame delay, encoded bytes, audio data and discards. Distinct
  recurring images on two displays need a shared timebase for a physical latency
  or sync claim. Use median/p95/p99, method, sample count and uncertainty
  according to the [benchmark method](../../benchmarks/README.md).
- Record each original criterion separately. A codec listing or software
  run only supports that observation. Current `PrivateDevices=yes` keeps
  dedicated physical GPU and HID integration outside the experimental worker's
  demonstrated route. Exclusive GPU allocation, physical pad ownership,
  sound/photons from the real devices and valid game-profile recovery are
  explicit pending questions.
- Submit the [result template](result-template.json), sanitized aggregates,
  failure and cleanup notes. Use `null` for unmeasured values. Apply the
  [privacy procedure](../../research/privacy-review.md) before sharing.

## Cleanup and recovery

1. Revoke each test grant; disconnect both clients and close their tunnel
   processes. Quit the operator console with `quit`. Record whether the
   service exited, the reservations emptied, and worker runtime directories
   were reclaimed.
2. If the console becomes unavailable, use SIGTERM on the confirmed operator
   PID and check the same cleanup. Restart only on the confirmed same private
   save directory. The controller reconciles its own token's service units
   before accepting work. A surviving namespace or unreclaimed worker is a
   failed trial. Keep the failure and seek maintainer review before a retry.
3. Reverify host identity and obtain new authorization after relevant restart.
   Preserve the root-managed save state if testing recovery. Remove test
   credentials from the operator's workspace after documentation and close
   all owned test routes. Keep sanitized metrics and game-state digests only.

The hosted workflow is a separate, disposable software reproducibility case.
The GitHub runner's virtual X11/audio, offscreen Qt and software namespaces
cannot satisfy physical or release acceptance by themselves.
