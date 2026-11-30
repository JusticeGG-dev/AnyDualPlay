# Prepared private-device connection

The integrated worker accepts TLS on numeric IPv4 loopback. The operator
decides which service and owner each device may reach. Host certificates,
ephemeral ports and approvals are per worker. A restart requires fresh
certificate trust and approval.

The following setup is prepared for a separately authorized private
network or an equivalent same-machine fixture. Keep the SSH account
unprivileged and use the operator's existing authenticated private SSH
service. Scope authorized keys to local forwarding and the permitted
destination where the SSH owner can provision a restricted account.
Confirm the host SSH key through a trusted channel and keep both tunnel
endpoints loopback:

```sh
ssh -N -T -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes \
  -L 127.0.0.1:"$adp_client_port":127.0.0.1:"$adp_worker_port" "$adp_ssh_host"
```

1. Start the [integrated lab](report.md) on an expendable Linux host.
2. Read the worker endpoint with `endpoint SLOT`. Through the local
   operator, stage a copy of the public certificate only, then transfer
   it using the trusted channel. Compare its SHA-256 certificate fingerprint.
3. On the test client, enter the local forwarded URL in the existing Qt
   client and select that certificate. Pair using a fresh approval from
   `approve SLOT`. Pair the second authorized device with a different
   worker and approval.
4. Confirm both flows and attempt reconnect and targeted revoke in both
   directions. Block stale grants, old certificates and incorrect
   pairing. Close the tunnels and quit the operator process.

Retain timing, versions and outcomes through the
[hardware protocol](../phase-7a/hardware-protocol.md). Keep addresses, keys,
raw authorization material and unrelated user data private. This phase's
authorized traffic stays on the disposable runner.
