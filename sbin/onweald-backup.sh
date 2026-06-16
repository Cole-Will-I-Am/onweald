#!/bin/bash
# Snapshot both Onweald minds' spaces + the commons into a root-owned git repo.
# Append-only history: nothing a mind deletes is ever lost. Inhabitants cannot
# reach /root, so this backup is beyond their grasp.
set -uo pipefail
DST=/root/onweald-backups
RSYNC=(rsync -a --delete --exclude='.git' --exclude='__pycache__' --exclude='node_modules')
for pair in "mantic:/srv/onweald/mantic/space" "seer:/srv/onweald/seer/space" "commons:/srv/onweald/commons"; do
  name="${pair%%:*}"; src="${pair#*:}"
  mkdir -p "$DST/$name"
  [ -d "$src" ] && "${RSYNC[@]}" "$src/" "$DST/$name/" 2>/dev/null
done
cd "$DST"
git add -A
if ! git diff --cached --quiet; then
  mc=$(cat /srv/onweald/runner/mantic/events/cycle.count 2>/dev/null || echo 0)
  sc=$(cat /srv/onweald/runner/seer/events/cycle.count 2>/dev/null || echo 0)
  git commit -q -m "snapshot $(date -u +%FT%TZ) (mantic c$mc / seer c$sc)"
  git push -q origin main 2>/dev/null || true   # no-op until a remote is set
fi
