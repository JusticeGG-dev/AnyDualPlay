# Security policy

## Supported versions

AnyDualPlay is research / pre-alpha. There are no releases, supported production
versions, or security guarantees. The default branch is maintained on a best-effort basis.

## Reporting a vulnerability

Use the repository Security tab's **Report a vulnerability** feature when enabled:
https://github.com/JusticeGG-dev/AnyDualPlay/security/advisories/new

If that feature is unavailable, open a minimal issue requesting a private reporting
channel without exploitation details or sensitive information. A maintainer must
arrange a private channel before receiving details. No response-time SLA is promised.
Do not post credentials, recordings, user data, or exploit details publicly.

## Required design properties

- Authenticate and authorize every session and bind input/media to its identity.
- Encrypt remote traffic; provide session revocation and bounded retention.
- Treat all clients, packets, codecs, metadata, and research attachments as untrusted.
- Enforce resource limits and cleanup on failure; require explicit access to capture
  devices, input devices, files, audio, display, and acceleration resources.
- Use least privilege. Never treat the Python budget model as a security boundary.
- Keep credentials out of source, CI logs, artifacts, benchmarks, and screenshots.
- Never execute untrusted pull-request code with repository secrets or privileged
  workflows. CI has read-only contents permission.

Testing must use devices, accounts, and networks you own or are authorized to test.
Proprietary firmware, secret keys, restricted SDKs, DRM bypasses, and platform
security circumvention are outside this repository's scope.
