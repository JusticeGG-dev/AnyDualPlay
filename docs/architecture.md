# Architecture hypothesis

This is a proposed architecture, not an implemented system.

A host supervisor would authenticate clients, authorize sessions, reserve
resources, start one workload per session, bind its display/audio/input routes,
encode media, and transport it to an authorized client. A TV, desktop, or mobile
client would decode media and submit input only for its authorized session.

## Independence contract

Each session needs its own identity, workload state, input route, media route,
resource ownership, and lifecycle. Killing or disconnecting one session must not
misroute input or terminate another. Shared GPU/encoder capacity requires explicit
admission control. A single console output mirrored to clients fails this contract.

## Trust boundaries and lifecycle

Clients and networks are untrusted. Authenticate before allocating expensive
resources. Use a state machine: requested -> authorized -> reserved -> running ->
draining -> terminated. Every failure after reservation must release resources;
reconnect must reauthorize and must not resurrect revoked access.

OS-enforced CPU/memory/device limits, per-session credentials, bounded queues,
transport encryption, privilege separation, and auditable ownership are required.
The Python model exercises only local bookkeeping; it supplies none of these
security boundaries. Runtime enforcement remains an open design task.

## Open decisions

Host isolation primitive, capture APIs, encoder scheduling, transport, codec and
patent policy, client toolkits, persistence, telemetry consent, and authentication
are undecided. Record alternatives and evidence before adoption. Linux results
must not be generalized to SteamOS, macOS, Windows, or consoles.
