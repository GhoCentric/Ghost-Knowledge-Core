# Developer integration complexity — Stage 4 research checkpoint

Bounded owner-authorized research publication, not a production promotion, package release, or independent certification. Historic qualification receipts retain their original private-stage authorization flags; this checkpoint is the later, research-only authorization.
Frozen research parent: `9125b284e06a8916a9e3801e9a0c4b8affe77070`. UI-only reanchor: `2bfe7557101fa4608d843eed22b216d0d1488a02`.

Both implementations satisfy all 71 predeclared steps (26 denials, three retries and three roundtrips). Shared host changes were sufficient; no backend-specific Stage 4 additions were required. The architecture therefore did not demonstrate a differential maintenance benefit in these five requests. Human effort is unmeasured; source and decision counts are proxies, not effort or semantic complexity.

| Request | Steps | Retained runs | Shared lines | AST statements | Decision proxy |
|---|---:|---:|---:|---:|---:|---:|
| R1 | 14 | 18 | 79 | 60 | 32 |
| R2 | 12 | 36 | 50 | 41 | 20 |
| R3 | 9 | 54 | 12 | 10 | 4 |
| R4 | 13 | 72 | 12 | 10 | 1 |
| R5 | 23 | 90 | 22 | 19 | 3 |

135 matched pairs / 270 individual original benchmark runs across successive cumulative profiles (not 270 independent scenarios). Additional diagnostic studies: 144 attribution and 288 fused-read runs; separate protocols, not pooled.

| R5 profile | Conventional median ms | Ghost median ms | Paired median ratio |
|---|---:|---:|---:|
| combined_restore | 2.609336 | 4.492031 | 1.7364 |
| expiry_boundary | 0.943985 | 1.582734 | 1.6770 |
| fact_revocation | 1.042539 | 1.656680 | 1.5850 |
| faction_change | 0.631562 | 1.027578 | 1.6355 |
| local_withdrawal | 0.828398 | 1.370977 | 1.6325 |

Fused reads reduced query overhead in four earlier profiles (paired wall ratios 1.42–1.49); R5 verified fused parity only, not fused performance. Ghost remains slower on these original-projection profiles. Full session restoration is trusted, same-version, same-fact-configuration only; stricter Ghost validation is not equivalent to conventional trusted-save validation.

The published ZIP contains exact research sources and fixtures, separate from production. Extract to an empty directory and run `python reproduce4.py /absolute/path/to/this/checkpoint`. Optional repeat timing is described inside that script. The original private manifests and selection records identify omissions; private logs, raw coverage paths, device backups and profiler reports are not published. Target coverage summaries are in qualifications.

Stage 4C planned isolated mutation experiment and independent review are **pending**, not implied by passing coverage. No aggregate winner, no universal speed, security, adoption or commercial-value claim. The game is a demonstrator, not a product-value measurement.
