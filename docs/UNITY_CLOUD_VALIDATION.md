# Unity cloud validation

The Unity adapter now has real Unity EditMode tests and a GitHub Actions/GameCI workflow.

## What the cloud run is intended to prove

A successful run will provide evidence that Unity 6000.7.0f1 can:

- resolve the package,
- resolve `com.unity.nuget.newtonsoft-json`,
- compile the runtime assembly,
- compile the test assembly,
- compile `HttpGhostTransport` against Unity networking APIs,
- execute the C# contract tests,
- preserve the no-manual-`source_id` convenience path.

This is stronger than a plain .NET compile because the code is compiled by the Unity Editor.

It is still not the same as a human running a gameplay scene interactively.

## Workflow

The workflow is:

```text
.github/workflows/unity-package-tests.yml
```

It is intentionally `workflow_dispatch` only. It will not create failing CI runs on every push before Unity licensing is configured.

The package is tested directly with GameCI package mode:

```text
packageMode: true
Unity: 6000.7.0f1
testMode: editmode
```

## Current blocker: Unity Personal activation

The workflow requires these GitHub Actions secrets:

```text
UNITY_LICENSE
UNITY_EMAIL
UNITY_PASSWORD
```

For a Unity Personal license, the current GameCI flow requires a `.ulf` license file generated through Unity Hub once on a computer.

Therefore the repository can prepare the complete cloud harness from Android, but a successful Unity cloud execution cannot honestly be claimed until that license bootstrap has happened.

Do not commit the license, email, or password to the repository.

## When temporary computer access becomes available

1. Install/open Unity Hub.
2. Sign in to the Unity account intended for CI.
3. Add/activate a Unity Personal license so a `.ulf` file is created.
4. Copy the `.ulf` contents into the repository Actions secret `UNITY_LICENSE`.
5. Add `UNITY_EMAIL` and `UNITY_PASSWORD` as Actions secrets.
6. Sign out of Unity Hub after copying the Personal license, per GameCI's current activation guidance.
7. In GitHub Actions, manually run **Unity package tests**.

Only after that workflow passes should the repository claim verified Unity compilation.
