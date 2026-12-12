# Flattened DIY correction candidate

This experiment removes the layered/inheritance structure from the passing
DIY correction-integrity candidate.

The flat candidate is mechanically derived from the already-passing source:

- base helpers and non-overridden behavior come from the representative DIY candidate,
- integrity-sensitive overrides come from the hardened candidate,
- the result is emitted as one standalone class,
- there is no inheritance from either prior research implementation,
- there are no runtime imports from either prior research implementation.

The target remains exactly the same:

- 54 substantive current-state correction tests,
- legacy v1 snapshot migration excluded,
- exact Ghost error wording excluded,
- exact Ghost record numbering excluded.

The purpose is to measure required implementation complexity without counting
shadowed base methods from the layered research architecture.
