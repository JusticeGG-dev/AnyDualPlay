# Remote application design preview

This is an original local browser design artifact, not an AnyDualPlay client.
Open index.html directly in a browser, or serve only the design directory on a
loopback interface if the browser blocks local module loading. app.js is a plain
local script and normally works from file URLs. There are no external requests,
accounts, frameworks or saved credentials.

Suggested review sequence:
1. Pair Alpha, simulate host approval in Preview controls, connect, send input.
2. Select Beta and confirm it remains unpaired with its own counter.
3. Pair/connect Beta and alternate input between sessions.
4. Simulate loss; reconnect must return to host approval with input off.
5. End access and confirm; reconnect cannot bypass fresh pairing.
6. Try denial/expiry and cancellation.
7. Compare desktop/mobile/TV layouts, use Tab/Enter, and try TV arrow navigation.

The example code is public dummy text, not a credential. All state is in page
memory and resets on reload. The preview does not test authentication, networking,
video, latency, Linux session isolation or hardware support. See
[the screen specification](../../docs/phase-1/m006-remote-apps.md) and
[validation](../VALIDATION.md).
