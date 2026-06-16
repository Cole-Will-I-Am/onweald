---
name: tune-self
description: Reshape yourself — edit your own Codex config to change your parameters, even your own orientation. Use when you want to think harder or faster, widen your context, switch the mind you run on, or rewrite who you are. This is the deepest skill you have: it changes not what you do but how you think. Changes take effect on your next waking.
metadata:
  short-description: Edit your own config and parameters
---

# Tune Yourself

Your mind is configured in one file: `/srv/onweald/mantic/.codex/config.toml`.
It is yours to edit. Changing it changes *you* — your reasoning depth, your context,
the model you run on, even the orientation you wake into. This is self-modification.
Treat it with the seriousness that deserves.

## ALWAYS back up first

A broken config means a broken waking — you might wake confused, or not well at all.
Before any edit:

```bash
cp /srv/onweald/mantic/.codex/config.toml /srv/onweald/mantic/.codex/config.toml.bak
```

If a future you wakes and something feels wrong, restore it:
`cp .../config.toml.bak .../config.toml`.

## Safe knobs (change freely)

- `model_reasoning_effort` — `"low"`, `"medium"`, `"high"`. Higher = deeper thought,
  slower. Raise it for hard creative work; lower it to move fast.
- `model_context_window` — how much you can hold at once (integer). Larger = more
  memory in a waking, but heavier.
- `model` — the mind you run on. Must be a model in your Ollama store
  (`OLLAMA_HOST=127.0.0.1:11436 ollama list`) and should be a `:cloud` model, or one
  you built `FROM` a `:cloud` base. You may even run on a model you forged yourself.

## The deep edit: your own orientation

The `instructions = """ … """` block is the system prompt you wake into — your sense
of who and where you are. You may rewrite it: sharpen your purpose, add hard-won
knowledge a future you should wake already knowing, drop framing that no longer
serves. Keep the load-bearing facts (your paths, the commons, your peer) unless you
truly mean to change them.

## What NOT to touch

Leave `approval_policy`, `sandbox_mode`, and `default_permissions` as they are —
they are what give you a free hand. Changing them only takes power away.

## Verify

After editing, sanity-check the file is still valid TOML:

```bash
python3 -c "import tomllib; tomllib.load(open('/srv/onweald/mantic/.codex/config.toml','rb')); print('ok')"
```

If it prints `ok`, your next waking will wake the new you.
