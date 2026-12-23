SIGNAL RUN II — CROSSED SIGNALS
GhoCentric / Ghost Knowledge Core developer demonstrator
Scope: one guided tactical level; evaluation only, not a production SDK.

The host game chooses movement, sight, pursuit, radio delays, tool rules, gate locks and objectives. Ghost stores actor-local records, corrections and provenance. The conventional implementation is the existing competent, narrowly scoped trusted-save single-fact ledger. Both run every accepted or rejected command and compare normalized state. There is one playable mode. The collapsed Developer diagnostics panel compares both implementations, and the game inspector displays the matched NPC state. No intentionally deficient global-state opponent. Identical gameplay is evidence of bounded parity, not proof of a product advantage.

The real, exact optimized Python engine is loaded in a browser worker via Pyodide 0.27.7 (pinned CDN runtime); no JavaScript simulation or server fallback. First load requires internet and a compatible browser with WebAssembly and Web Workers. Source hashes and deterministic native-versus-browser trace comparisons are verified before the game becomes playable. The hash manifest is a reproducibility check, not a substitute for trusted hosting or cryptographic signatures. Source assets are visible to browser users. The underlying preview remains proprietary evaluation code; this demonstrator grants no additional SDK license or production authorization.

Controls: arrows move one accepted turn; collect A/B; avoid guards; stand on or beside J to jam and D to plant a decoy. North is up; the compass labels all map directions. Decoys inject a false sector observation into the nearby faction sensor; they cost a charge and a turn, do not move the player, and may be corrected by direct sight. Sight and Radio buttons only hide/show map overlays; they do not disable sight, reports, or advance time. The guide explains these tools, guard knowledge and gate locks. Checkpoint is in memory, reset and page reload start a fresh run. Open Developer diagnostics to download the browser verification receipt or gameplay evidence locally; no game telemetry is uploaded. The external runtime CDN receives ordinary HTTP requests. Timing is instrumented per-command Python work, not FPS or a fair overall benchmark. Memory measurement is omitted in the browser. Browser verification receipt is a reproducibility artifact, not cryptographic attestation. Public use is scoped to this demonstrator.

Repository: https://github.com/GhoCentric/Ghost-Knowledge-Core
Exact research checkpoint: ee4dadc10efeedf65d74c6a3fae6b81156c217ab

Readability update: role-based map symbols, higher contrast sight tiles with split faction overlap, current-turn signal feedback from matched events, and extraction summary. The best turn count is stored only in this browser when available; no data is uploaded. Rules, level, Python sources and native acceptance contract are unchanged.

The Field Guide appears before the gameplay board. The introduction clarifies that Signal Run II is a demonstration of the knowledge engine, which informs host-controlled NPC reactions and movement.

Control stability: gameplay buttons sit directly below the map. Layer toggles, instructions, legend, gate details, radio/decoy feedback and mission results follow the controls. Only variable status areas above or within the controls reserve space. Long messages in those areas remain scrollable.
