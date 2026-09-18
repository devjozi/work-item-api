# Build notes

The point of this repository is to make operational reasoning inspectable.

**Liveness vs readiness:** a process can answer HTTP while its database is unusable. Keep process failure and dependency failure as separate signals.

**State as an invariant:** ALLOWED_TRANSITIONS is the rule. A worker should not be able to invent impossible lifecycle states by writing arbitrary strings.

**Migration-first startup:** the runtime artifact applies its schema before serving traffic. The startup contract is therefore explicit and reproducible.

**Graceful shutdown:** the lifespan boundary owns resource cleanup. Signal handling belongs to the server; resource disposal belongs to the application lifecycle.

**Recovery as executable work:** backup and restore are scripts plus a drill, not a paragraph claiming that recovery exists.

Useful drills: add a cancellation state; swap the configured database backend; add an integration test that makes readiness fail; then explain which boundary changed and which did not.
