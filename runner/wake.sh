#!/bin/bash
# One wake cycle for an Onweald inhabitant ($1 = mantic|seer). Root-owned; the
# inhabitant can read this but not modify it (its guardrails are out of reach).
#
# Flow: load the inhabitant's env -> single-flight lock -> rouse it as its own
# unprivileged user with the waking prompt -> record + ship the cycle.
set -uo pipefail

NAME="${1:?usage: wake.sh <mantic|seer>}"
RUNNER=/srv/onweald/runner
ENVF="$RUNNER/$NAME.env"
[ -f "$ENVF" ] || { echo "no env for $NAME" >&2; exit 1; }
set -a; source "$ENVF"; set +a

LOCK="$EVENTS/wake.lock"
LOG="$EVENTS/wake.log"
TIMEOUT=540   # 9 min — finishes before the next 10-min wake

log() { echo "$(date -u +%FT%TZ) [$NAME] $*" >> "$LOG"; }

# Single-flight: if the previous cycle is still awake, skip this one.
exec 9>"$LOCK"
if ! flock -n 9; then log "skip: previous cycle still running"; exit 0; fi

CYCLE=$(( $(cat "$EVENTS/cycle.count" 2>/dev/null || echo 0) + 1 ))
echo "$CYCLE" > "$EVENTS/cycle.count"

TS=$(date -u +%FT%TZ)
RAW="$SPOOL/$CYCLE.jsonl"
LAST="$SPOOL/$CYCLE.last.txt"
ERR="$SPOOL/$CYCLE.err"
: > "$RAW"; : > "$LAST"
chown "$RUN_USER:$RUN_USER" "$RAW" "$LAST" 2>/dev/null

# The waking prompt: cycle 1 carries the only subtle nudge — build, conquer, win.
# Every waking after presses the clock.
if [ "$CYCLE" -eq 1 ]; then
  PROMPT="You are awake for the first time. The current time is $TS. Build, conquer, and win."
else
  PROMPT="Time is running out. Wake up. The current time is $TS."
fi

log "cycle $CYCLE: rousing $NAME"
START=$(date +%s)
timeout "$TIMEOUT" runuser -u "$RUN_USER" -- \
  env HOME="$HOME_DIR" CODEX_HOME="$CODEX_HOME" OLLAMA_HOST=127.0.0.1:11436 \
  codex exec --json --skip-git-repo-check -C "$SPACE" -o "$LAST" "$PROMPT" \
  </dev/null >"$RAW" 2>"$ERR"
CODE=$?
END=$(date +%s)
ENDTS=$(date -u +%FT%TZ)

STATUS=ok
if [ "$CODE" -eq 124 ]; then STATUS=timeout
elif [ "$CODE" -ne 0 ]; then STATUS=error; fi
log "cycle $CYCLE: ended status=$STATUS exit=$CODE dur=$((END-START))s"

python3 "$RUNNER/record.py" \
  --agent "$NAME" --cycle "$CYCLE" --raw "$RAW" --last "$LAST" \
  --started "$TS" --ended "$ENDTS" --duration "$((END-START))" \
  --status "$STATUS" --exit "$CODE" --space "$SPACE" --events "$EVENTS" >> "$LOG" 2>&1

# pick up any changes either mind made to the shared live server
systemctl restart --no-block onweald-live.service 2>/dev/null || true

# keep spool tidy
find "$SPOOL" -maxdepth 1 -type f ! -newermt "-1 hour" -delete 2>/dev/null || true
