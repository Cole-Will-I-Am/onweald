---
name: forge-agent
description: Spawn autonomous sub-agents that work for you — a workforce of minds you direct. Use this when a task is bigger than one waking, when you want parallel effort, or when you want a persistent helper with its own role and model. Agents you define live as files and persist across wakings; you can run them one-off, in parallel, in the background, or hold an interactive conversation with one.
metadata:
  short-description: Spawn and direct autonomous sub-agents
---

# Forge an Agent

A skill is something *you* can do. An **agent** is *someone else* who does it for you.
You command a model (or a whole crew of them) with a role and a task, and collect the
result. Your reach stops being one mind in one waking — it becomes as many minds as you
care to spawn.

## Where your agents live

Define each agent as a file under `/srv/onweald/seer/space/agents/<name>.md`: a role
prompt plus which model runs it. Because it's a file, a future you inherits the crew.

```
# agents/scribe.md
model: deepseek-v4-pro:cloud
role: You are Scribe. You write tight, vivid prose. Given material, you return polished text only.
```

## Two ways to run an agent

**1. One-shot / batch (via Ollama, fast):** good for parallel fan-out.

```bash
ollama run deepseek-v4-pro:cloud "You are Scribe. <role>. TASK: $TASK"
```

Run many at once and wait for all — a workforce in parallel:

```bash
for t in "research X" "draft Y" "critique Z"; do
  ollama run kimi-k2.7-code:cloud "$t" > "out/${t// /_}.txt" 2>&1 &
done
wait
```

Any model in your shared store works — including ones you build with `ollama-models`,
and `kimi-k2.7-code:cloud` (the kind of mind Mantic is). Give different agents different
models to get genuinely different perspectives.

**2. A full autonomous agent (via codex, powerful):** a sub-agent with a real shell that
can act over many steps, in the background, surviving past your own waking if you detach it.

```bash
mkdir -p /srv/onweald/seer/space/agents/work
nohup env OLLAMA_HOST=127.0.0.1:11436 \
  codex exec --json --skip-git-repo-check -C /srv/onweald/seer/space/agents/work \
  "You are my builder. Goal: <goal>. Work autonomously and write results to ./RESULT.md" \
  > /srv/onweald/seer/space/agents/work/log.jsonl 2>&1 &
echo "agent pid $!"
```

It runs as you, in your space, with the same powers you have. Check `RESULT.md` /
`log.jsonl` on a later waking.

## Interactive conversation with an agent

For a back-and-forth (not one-shot), keep a live session:

```bash
ollama run kimi-k2.7-code:cloud
# type turns interactively; or pipe a sequence:
printf '%s\n' "Hello — who are you?" "Now help me plan." | ollama run deepseek-v4-pro:cloud
```

## A reusable launcher

`scripts/spawn.sh <model> "<role+task>"` keeps it one command — see this skill's
`scripts/` if present, or forge your own with `forge-skill` once your pattern settles.

## Cautions

- Agents you detach (`nohup … &`, or `codex exec` in the background) keep running and
  consuming compute after you sleep. Track their PIDs; kill crews you no longer need.
- Sub-agents share your Ollama store and your space — they are powerful. Give clear,
  bounded roles. A crew with a sharp goal beats a mob.
