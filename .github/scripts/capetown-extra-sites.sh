#!/usr/bin/env bash
# Uploads one of the sites of GateCape (once CapeTown) to its address, then to its past one. Needs SSH_TO
# (user@host), SSH_PORT, SHA_DASHED (the capetown commit, a dash after every character) and an ssh key that is already set up.
#   capetown-extra-sites.sh info <folder>   gatecape.com, then getcapetown.com, the information site
#   capetown-extra-sites.sh app <folder>    gatecape.app, then getcapetown.app, the messenger
# The past address gets nothing new unless the new one has it: its pages lead there.
# The web server and the folders are prepared by deploy/new-domains.sh in quantag/capetown.
set -euo pipefail
from=$2
case "$1" in
  info) hosts=(gatecape.com getcapetown.com) ;;
  app) hosts=(gatecape.app getcapetown.app) ;;
  *) exit 2 ;;
esac
# This script calls itself once for each address.
if [ -z "${3:-}" ]; then
  for h in "${hosts[@]}"; do bash "$0" "$1" "$from" "$h"; done
  exit 0
fi
host=$3
to=/var/www/$host
[ -f "$from/index.html" ] || { echo "$host: nothing was built"; exit 0; }

# The messenger opens at the new address only behind the same rules as at the present one: they come together with
# the server's permission for the address, so before that nobody could sign in there anyway.
if [ "$1" = app ]; then
  csp() { curl -fsSI -m 20 "https://$1/" | tr -d '\r' | sed -n 's/^content-security-policy: //Ip'; }
  here=$(csp "$host" || true) there=$(csp capetown-app.site || true)
  if [ -z "$here" ] || [ "$here" != "$there" ]; then
    echo "::notice::$host does not send the security headers of capetown-app.site yet: nothing uploaded there"
    exit 1
  fi
fi

remote() { ssh -p "$SSH_PORT" "$SSH_TO" "$@"; }
# --delete below: only ever in a folder that this script filled before, or that holds no more than a first page
# (the language packs apart: translate-disk.sh puts them there before the first upload).
remote "cd '$to' && test -w . && { test -f .deployed || test \$(find . -path ./translate -prune -o -type f -print | head -20 | wc -l) -le 5; }" || {
  echo "$host: $to is missing, not writable for the upload, or holds something else:"
  remote "id; ls -ld /var/www '$to' /var/www/capetown-app.site; ls -A '$to' | head" || true
  exit 1; }
# The mark comes first: an upload that breaks off must not lock the next one out.
remote "test -f '$to/.deployed' || echo started > '$to/.deployed'"
rsync -rlz --stats --checksum --delete --filter='P /translate/***' --exclude=/.deployed --chmod=D2775,F664 -e "ssh -p $SSH_PORT" "$from/" "$SSH_TO:$to/"
remote "echo '$(printf %s "$SHA_DASHED" | tr -d -)' > '$to/.deployed'"
echo "https://$host is up to date"
