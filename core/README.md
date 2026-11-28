# Core

`session_budget.py` is a small executable reference model for atomic admission
against CPU units, memory MiB, and encoder slots. CPU units are arbitrary policy
units, not measurements or host percentages. It rejects duplicate identities and
overcommit and provides idempotent release. No workload is launched.

Future core contracts must bind authenticated identity to workload, input,
media, resource ownership, lifecycle state, and revocation. The model provides
no OS enforcement, authorization, network protocol, persistence, or multi-process
coordination. Do not use it as a production resource manager.
