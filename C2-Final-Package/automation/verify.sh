#!/usr/bin/env bash
set -euo pipefail
d="${STATE:-$HOME/.local/share/c2-identity-lab}"
url=https://localhost:18443/
request() { curl -fsS --cacert "$d/ca/root.pem" --cert "$d/windows/client.pem" --key "$d/windows/client.key" "$url"; }
login() { ssh -F /dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$d/ssh-client/known_hosts" -i "$d/ssh-client/$1" -p 22444 labadmin@localhost id -un; }
request
code=$(curl -s -o /dev/null -w '%{http_code}' --cacert "$d/ca/root.pem" "$url")
echo "No client certificate: HTTP $code"
[[ $code == 400 || $code == 403 ]]
login operator
if login guest; then exit 1; fi
echo "Wrong SSH principal refused"
