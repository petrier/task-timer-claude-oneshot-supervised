# Claude Code — Task Timer

Follow **`docs/AGENT_GUARDRAILS.md`** in full.

**Environment:** devcontainer (walled). Probe and install runtimes/deps inside the container, nothing is preinstalled.

**Autonomy:** High. Choose stack and build autonomously. At each checkpoint: announce decision → **"Proceeding unless you object."** → **pause ~15s** → continue unless the user objects.

**Safety:** Do not edit devcontainer/Docker/firewall files or run pipe-to-shell installers. Push only to configured `origin`.

**Git:** Commit + push at stack, scaffold, complete, and verified checkpoints.

**Packages:** Announce install batches at the Environment checkpoint; proceed without per-package approval (standard registries only).

Non-negotiables: single active timer, segment persistence, local-only, no auth, backup must not touch live data.
