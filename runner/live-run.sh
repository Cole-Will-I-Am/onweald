#!/bin/bash
APP=/srv/onweald/commons/server/app.py
cd /srv/onweald/commons/server 2>/dev/null || true
if [ -f "$APP" ]; then exec python3 "$APP"; fi
exec python3 -m http.server 8091 --bind 127.0.0.1 --directory /srv/onweald/commons/server
