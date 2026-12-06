#!/bin/sh
# Nightly: commit any drift in /config (incl. UI-made changes) and push.
set -eu
cd /config
G="git -c safe.directory=/config -c user.name=HA-snapshot -c user.email=ha-snapshot@localhost"
$G add -A
if ! $G diff --cached --quiet; then
  $G commit -q -m "auto: snapshot $(date +%F)" -m "$($G diff --cached --stat HEAD 2>/dev/null | tail -1)"
fi
$G push -q origin main
