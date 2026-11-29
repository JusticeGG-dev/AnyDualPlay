# Install and run the Linux lab

Use a disposable Ubuntu 24.04 x86-64 system and a non-root lab account.
Build the exact reviewed commit and record the package versions. The host runs
two owned workloads by default on independent software displays, with software
video, private PCM tones and a virtual Space input per slot. Its unprivileged
backend uses local bookkeeping and child limits. The separately tested
systemd/cgroup backend has independent users and aggregate CPU/RAM controls
and does not currently feed the graphical stack.

Install distro dependencies on the disposable system:

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y \
  build-essential cmake ninja-build python3 openssl qt6-base-dev libsdl2-dev \
  ffmpeg pulseaudio pulseaudio-utils xvfb xauth libx11-dev libxtst-dev
```

Build and install AnyDualPlay into a fresh prefix. Keep this terminal for
the host and a second terminal for each client. Pass the prefix path to those
terminals without copying any runtime secret.

```sh
adp_lab_prefix=$(mktemp -d)
cmake -S clients/shared -B work/native-build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build work/native-build --parallel 2
ctest --test-dir work/native-build --output-on-failure
cmake --install work/native-build --prefix "$adp_lab_prefix"
"$adp_lab_prefix/bin/anydualplay-lab-host" --sessions 2 --duration 300 --resolution 640x400
```

1. Start two instances of the installed `bin/anydualplay` from the prefix as
   the lab user. Add `--tv` for the optional TV layout.
2. Enter the numeric loopback HTTPS URL and select the public certificate
   printed by the host. Issue `approve alpha` on the host and use that code for
   the first client. Issue `approve beta` for the second. Codes are single-use,
   expire within 60 seconds and belong in the private operator terminal.
3. In each client, check that its own on-screen workload reacts to **Send
   Space**. Test **Disconnect** and **Reconnect** before using **End access**.
   Confirm the peer stays active. The host also accepts `revoke alpha` and
   `revoke beta`. A replacement host requires fresh pairing.
4. Quit both clients and enter `quit` on the host. Remove the dedicated
   install prefix with `cmake -E rm -rf "$adp_lab_prefix"`. The prefix contains
   the project installation. Distro dependencies are managed by Ubuntu and the
   build directory can be reused.

The CLI also defaults to the original 320×200 viewport. The 640×400 lab
profile requires the updated clients on every test client machine. The host
exposes numeric IPv4 loopback only. For an approved two-machine test on a
private lab network use the authenticated forwarding procedure in the
[hardware protocol](hardware-protocol.md).

For automated replay use the [CI workflow](../../.github/workflows/ci.yml).
The soak uses independent Python media clients. The separate Qt job exercises
the actual desktop and TV GUI, the private audio sink and virtual navigation.
