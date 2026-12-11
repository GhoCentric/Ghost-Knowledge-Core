# Witness → Dispatch → Officer integration proof

This proof models a small crime/witness information-flow scenario without adding behavior AI.

The host game still decides what happened, what each actor perceived, when communication occurs, and how officers react. Ghost Knowledge Core is tested only for information ownership and movement.

## Scenario

```text
WORLD
fight_001 happened in the plaza

WITNESS A
sees face + blue shirt + westward direction
does not see vehicle

        |
        | explicit report
        v

DISPATCH
gets only the witness information

        |
        | explicit broadcast
        v

OFFICER A
arrives knowing face + shirt + direction
does not know a vehicle

        |
        | direct observation
        v

OFFICER A personally sees red_sedan

OFFICER B does not magically gain red_sedan
```

A later witness correction changes the shirt from blue to gray. The correction must move explicitly:

```text
witness correction
    -> dispatch correction
    -> officer broadcast
```

It does not teleport downstream.

## Required gates

The proof fails unless all of these are true:

1. Witness knowledge is partial.
2. Dispatch receives only information actually reported.
3. Officer A has no vehicle knowledge before direct observation.
4. Officer B starts empty.
5. Dispatch cannot report a vehicle field it never received.
6. Officer A can gain vehicle knowledge through direct observation.
7. Officer A's vehicle observation does not leak to Officer B.
8. The witness correction stays local until reported.
9. Dispatch changes only after explicit correction delivery.
10. Officer A remains stale until dispatch explicitly broadcasts the correction.
11. Both officers can receive corrected shirt knowledge while Officer A alone retains vehicle knowledge.
12. Snapshot/restore preserves final actor views exactly.

Run:

```bash
python demo/witness_dispatch_officer.py
```

A passing result ends with `"pass": true`.
