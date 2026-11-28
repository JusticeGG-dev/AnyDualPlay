# ADR 0001: Linux first, console feasibility in parallel

Status: accepted initial project direction.

Linux is the first host experiment because independent display/workload sessions
and resource ownership can be investigated through public mechanisms. This is a
research rationale, not evidence that a particular solution works.

PS5 research runs in parallel with a go/no-go gate. Do not make Linux delivery
depend on console independence being possible. Desktop, mobile, and TV clients
share conceptual session contracts but require separate runtime evidence.

Revisit after the first reproducible Linux experiment and PS5 feasibility report.
