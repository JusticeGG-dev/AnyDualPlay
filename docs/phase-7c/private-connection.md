# Private transport qualification

Keep every AnyDualPlay endpoint on numeric IPv4 loopback. For two explicitly
authorized hosts, reuse a private SSH route with a restricted account, an
approved host key and the intended loopback destination. No public listen
address, port forwarding on an Internet router, or public relay is required.

1. The host operator provisions an owned slot and confirms its loopback
   endpoint. Transfer only the exported public TLS certificate via an
   authorized channel and independently compare its SHA-256 fingerprint.
2. The client operator verifies the SSH host key out of band and installs it
   in the known-hosts file for the approved host. Set the forwarded local port
   to one unused loopback port per client/slot. Keep agent forwarding off.
3. Start the tunnel with exit-on-forward-failure and strict host-key checking.
   Substitute the previously reviewed values. No remote shell is needed.

```sh
ssh -N -T -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes \
  -o ForwardAgent=no \
  -L 127.0.0.1:"$adp_local_port":127.0.0.1:"$adp_host_port" "$adp_approved_ssh_host"
openssl x509 -in "$adp_public_certificate" -noout -fingerprint -sha256
```

4. Configure the Qt client with `https://127.0.0.1:<local-port>`, the expected
   TLS certificate and the current one-use approval. Use an independently
   vetted code channel. Verify the expected route and peer continuity, revoke,
   stop the tunnel and capture the outcome.

The CI harness creates two temporary Linux network namespaces connected only
by a veth pair without a default route. It launches an ephemeral OpenSSH
daemon inside the host namespace, pins its key, allows local forwarding to the
exact two worker loopback ports, and disables SSH sessions. The Qt clients
remain unprivileged and use certificate verification through those forwards.
A wrong-session certificate is rejected before pairing. This tests a private
network implementation and provides no physical two-machine evidence. Consult
the [OpenSSH manuals](https://www.openssh.org/manual.html) for the controls.
