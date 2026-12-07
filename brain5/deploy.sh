#!/bin/sh
# Deploy the Brain5 shadow add-on source from this repo to the HA host and
# update the add-on. Copies only the runtime files below to
# /addons/brain5_shadow, over the NUC -> HA SSH hop, then reloads the store and
# updates local_brain5_shadow. Takes no arguments.
#
# Usage: /config/brain5/deploy.sh
set -eu

APP=/config/brain5/app
FILES="app.py planner.py sources.py policy.json config.json Dockerfile tests/test_shadow.py"
SSH="ssh -F /data/home/.ssh/config -o UserKnownHostsFile=/data/home/.ssh/known_hosts -o BatchMode=yes"

cd "$APP"
python3 -m unittest discover -s tests -q
version=$(python3 -c "import json;print(json.load(open('config.json'))['version'])")
echo "Deploying Brain5 $version"

# shellcheck disable=SC2086
tar cf - $FILES | $SSH nuc "ssh -o BatchMode=yes ha 'cd /addons/brain5_shadow && sudo -n tar xf - --no-same-owner && sha256sum $FILES'"
echo "Local hashes:"
# shellcheck disable=SC2086
sha256sum $FILES

# Reload the store and update through the Supervisor API (the host's `ha` CLI
# has no token over SSH).
H="Authorization: Bearer $SUPERVISOR_TOKEN"
curl -sf -X POST -H "$H" http://supervisor/store/reload >/dev/null
curl -sf -m 580 -X POST -H "$H" http://supervisor/store/addons/local_brain5_shadow/update >/dev/null || \
  curl -sf -m 580 -X POST -H "$H" http://supervisor/addons/local_brain5_shadow/rebuild >/dev/null
curl -sf -H "$H" http://supervisor/addons/local_brain5_shadow/info | \
  python3 -c "import json,sys;d=json.load(sys.stdin)['data'];print('installed',d['version'],'state',d['state'])"
