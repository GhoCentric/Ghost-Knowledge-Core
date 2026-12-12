# Playable browser demo

The browser demo visualizes the same witness -> dispatch -> officer causal-information scenario already proven against the Python reference bridge.

It is not a second implementation of Ghost logic. `demo/browser_demo_data.py` runs the verified bridge operations and exports the timeline. The HTML embeds that exported state and lets a viewer move through it visually.

## Open on Android

Open:

```text
demo/browser/index.html
```

No server, package manager, build step, network connection, or external asset is required.

## Final state

```text
Officer A:
- face seen
- direction west
- shirt gray
- vehicle red sedan

Officer B:
- face seen
- direction west
- shirt gray
- no vehicle
```

The repository tests require `scenario.json` and the JSON embedded in `index.html` to exactly equal the state exported by `demo/browser_demo_data.py`. If the Python scenario changes without regenerating the visual demo, tests fail.

## Causal flow visuals

The browser now makes the transfer mechanism explicit:

- transmitted knowledge draws a sender-to-receiver line and payload packet,
- direct observations use a local green highlight instead of a transmission line,
- forbidden information transfer uses a red line, payload, and rejection mark,
- correction packets are computed from the difference between consecutive proven actor states.

The visualization layer does not mutate scenario state. It only renders the already exported verified timeline.

## Mobile clarity layout

On phone-sized screens, the demo now prioritizes a simple causal strip above the scene:

```text
FROM  ->  WHAT MOVED  ->  TO
```

Direct observations are labeled as local/world-to-actor events. Forbidden transfers use a red rejection marker. The crossing line/packet overlay is hidden on mobile so the viewer does not have to decode geometry while also reading actor state.

The actor cards remain the authoritative visible knowledge state after each step.

## Auto play behavior

Auto play advances one causal step every 2.1 seconds.

If Auto play is pressed while the demo is already on the final step, it restarts from Step 1 and then continues forward. Pressing Back, Next, or Stop cancels the current auto-play timer cleanly.

The browser uses a chained `setTimeout` rather than `setInterval` so only one pending transition exists at a time.

## Interactive vehicle branch

At the step where Officer A directly observes the red sedan, the demo exposes one deliberate what-if choice:

```text
Keep vehicle local
or
Report vehicle to Dispatch
```

If kept local, Officer B remains vehicle-blind.

If Officer A reports the sedan to Dispatch, Dispatch now has legitimate vehicle knowledge and could pass it to Officer B.

The branch is explanatory and does not mutate the verified linear timeline embedded in the demo. The canonical scenario remains unchanged and parity-tested.

## GitHub Pages

The repository includes `.github/workflows/pages-demo.yml`, which deploys `demo/browser/index.html` as the site root using GitHub Pages Actions.

Before the first deployment, set the repository Pages source to GitHub Actions under Settings -> Pages -> Build and deployment -> Source.

## Scene and world reference

The public demo now starts with a short scene description and a visually distinct `Player / World Reference` panel.

The panel explains the objective reference used by the demonstration:

```text
player shirt: gray
direction: west
vehicle: red sedan
```

It also states the core rule directly:

> World truth is not automatically NPC knowledge.

This panel is explanatory presentation context. It does not add a new Ghost runtime authority layer or mutate the verified 10-step timeline. The actor cards remain each actor's current knowledge state.

## Pages deployment ordering

The Pages workflow uses two jobs:

```text
build
  -> prepare _site
  -> upload github-pages artifact

deploy
  -> needs: build
  -> deploy uploaded artifact
```

This ordering prevents the deploy action from racing the Pages artifact upload.
