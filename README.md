# Task Timer — Claude One-Shot (Supervised)

Greenfield build experiment: a coding agent builds a version of [Task Timer](https://github.com/petrier/Task_Timer) from a stack-agnostic functional spec, with supervised guardrails (checkpoints, safety boundaries, milestone pushes).

This repo documents **what was given to the agent** and **what the agent produced**.

## Baselines

| Reference | Location | Purpose |
|-----------|----------|---------|
| **Original monolith** | [`Task_Timer`](https://github.com/petrier/Task_Timer) @ [`snapshot/monolith`](https://github.com/petrier/Task_Timer/releases/tag/snapshot%2Fmonolith) | Frozen pre-refactor app — manual Flask implementation |
| **Pre-agentic spec** | Baseline commit on **this** repo | Exact inputs before any agent wrote application code, acts as a revert point |

The monolith snapshot is the **comparison** baseline what can be used as reference.  
This commit includes the foundation of all instructions for the  agent.

## This experiment parameters

| Parameter | Value |
|-----------|--------|
| **Agent / harness** | Claude Code (devcontainer) |
| **Run type** | One-shot greenfield |
| **Supervision** | Supervised, quick checkpoints with 15s pause, and two checkpoints that require confirmation from the user | also hard safety stops |
| **Spec** | All the specs are derived from monolith  (`snapshot/monolith`) |
| **Stack constraint** | None (agent chooses autonomously) |
| **Environment** | Walled devcontainer; runtimes/deps installed inside container |


## Agent process results, description of app functionality and architecture